from __future__ import annotations

import os

from pathlib import Path
from typing import Any

from .ingest import CorpusStore
from .mistral import MistralClient, MistralAdapter
from .models import Answer, Chunk, Visibility
from .policies import truth_claim_warnings
from .provider_adapter import LocalAdapter, ProviderAdapter, select_provider
from .retrieval import (
    CanonicalLibraryRetriever,
    FederatedCanonicalRetriever,
    HybridRetriever,
)
from .runtime_research_bridge import RuntimeResearchBridge
from .integrated_runtime import canonical_root, full_health


class MilkAI:
    """Sovereign core: works offline with LocalAdapter; uses a ProviderAdapter
    (MistralAdapter, future OpenAI/Anthropic adapters) only when available.

    The core never imports a vendor SDK directly - it depends on the
    ``ProviderAdapter`` abstraction. ``mistral`` is accepted for backward
    compatibility and wrapped in ``MistralAdapter``.

    Model routing (2026-09-19): ``query`` accepts a ``channel`` (atlas_publico,
    dominio_milk, perfil_publico, documental). The channel selects the local
    Ollama model per the canonical policy in ``model_routing.py``.
    """

    def __init__(
        self,
        state_dir: Path,
        *,
        provider: ProviderAdapter | None = None,
        mistral: MistralClient | None = None,
        semantic: bool = False,
        remote_allowed_layers: set[str] | None = None,
        indexed_only: bool = False,
    ):
        self.state_dir = state_dir
        self.canonical_root = canonical_root(__file__)
        self.integrated_health = {
            "status": "AVAILABLE",
            "command": "milk-ai health",
            "canonical_root": str(self.canonical_root),
        }
        self.store = CorpusStore(state_dir / "corpus")
        if provider is None and mistral is not None:
            provider = MistralAdapter(mistral)
        self.provider = select_provider(provider)
        self.remote_allowed_layers = remote_allowed_layers or {"publica", "licenciavel"}
        self.indexed_only = indexed_only
        self.refresh(semantic)
        # MILK_RESEARCH_CONTEXT_RUNTIME_V1
        self.research_bridge = RuntimeResearchBridge(self.canonical_root)

    def refresh(self, semantic: bool = False) -> None:
        library_path = (
            self.canonical_root.parent
            / "AppData/Local/MILK_BIBLIOTECA_COGNITIVA_SOBERANA_PERMANENTE"
            / "MILK_BIBLIOTECA_PERMANENTE.sqlite"
        )

        if self.indexed_only:
            if semantic:
                raise ValueError("INDEXED_MODE_IS_LEXICAL")
            if not library_path.is_file():
                raise FileNotFoundError("CANONICAL_V4B_INDEX_UNAVAILABLE")
            self.retriever = FederatedCanonicalRetriever(CanonicalLibraryRetriever(library_path))
            self.retrieval_coverage = {
                "canonical_v4b_chunks": self.retriever.canonical_chunks,
                "legacy_chunks": 0,
                "mode": "CANONICAL_V4B_INDEX_ONLY",
                "read_only": True,
                "reindexed": False,
            }
            return

        embed = self.provider.embeddings if self.provider.available() and not self.provider.is_local and semantic else None
        legacy_retriever = None
        if embed is None and (self.state_dir / "retriever_cache" / "LEGACY_DISK_CACHE.json").is_file():
            from .legacy_cache_integration import open_federated_cache

            legacy_retriever = open_federated_cache(self.state_dir, self.store.documents_dir)
        if legacy_retriever is None:
            legacy_retriever = HybridRetriever(
                self.store.chunks(),
                embed=embed,
                cache_dir=os.path.join(str(self.state_dir), "retriever_cache"),
            )
        if library_path.is_file():
            self.retriever = FederatedCanonicalRetriever(
                CanonicalLibraryRetriever(library_path), legacy_retriever
            )
            self.retrieval_coverage = {
                "canonical_v4b_chunks": self.retriever.canonical_chunks,
                "legacy_chunks": self.retriever.legacy_chunks,
                "mode": self.retriever.mode,
                "read_only": True,
                "reindexed": False,
            }
        else:
            self.retriever = legacy_retriever
            self.retrieval_coverage = {
                "canonical_v4b_chunks": 0,
                "legacy_chunks": len(legacy_retriever.chunks),
                "mode": "LEGACY_ONLY_LIBRARY_UNAVAILABLE",
                "read_only": True,
                "reindexed": False,
            }

    def ingest(
        self,
        path: Path,
        visibility: Visibility = Visibility.RESTRICTED,
        *,
        secret_mode: str = "quarantine",
    ) -> list[dict[str, Any]]:
        if self.indexed_only:
            raise PermissionError("INDEXED_MODE_IS_READ_ONLY")
        results = self.store.ingest_tree(path, visibility=visibility, secret_mode=secret_mode)
        self.refresh(semantic=False)
        return results

    def update_governance(self, source_id: str, changes: dict[str, Any], **audit: Any) -> dict[str, Any]:
        if self.indexed_only:
            raise PermissionError("INDEXED_MODE_IS_READ_ONLY")
        result = self.store.update_governance(source_id, changes, **audit)
        self.refresh(semantic=False)
        return result

    @staticmethod
    def silence_expression() -> Answer:
        """Retain declared silent actuation without invoking any provider."""
        payload = LocalAdapter().grounded_answer("", [], expression_state="SILENCE")
        return Answer(text="", state="SILENCE", confidence="not_applicable",
                      citations=[], facts=[], inferences=[], unknowns=[], warnings=[],
                      model=payload["model"], expression={
                          "choice_state": "SILENCE", "legitimate_actuation": True,
                          "semantic_inference": None, "consent": None, "refusal": None,
                          "publication_authorised": False,
                          "automatic_followup_authorized": False,
                          "origin": "CALLER_DECLARED_NOT_MODEL_INFERRED"})

    def query(
        self,
        question: str,
        limit: int = 5,
        visibility: set[str] | None = None,
        channel: str = "dominio_milk",
        *, expression_state: str | None = None,
        focus_queries=(),
    ) -> Answer:
        if expression_state not in (None, "SILENCE"):
            raise ValueError("Unsupported explicit expression state")
        if expression_state == "SILENCE":
            return self.silence_expression()
        focus_reference = None
        if focus_queries != ():
            if self.provider.is_local is not True:
                raise ValueError("PRIVATE_DOCUMENTARY_FOCUS_REQUIRES_LOCAL_PROVIDER")
            if visibility is not None and "restrita" not in visibility:
                raise ValueError("PRIVATE_DOCUMENTARY_FOCUS_NOT_IN_REQUESTED_VISIBILITY")
            focus_reference = self.research_bridge.technical_reference_focus_context(question, focus_queries)
        # Canonical channel routing: pick the local Ollama model before synthesis.
        if isinstance(self.provider, LocalAdapter):
            self.provider.set_channel(channel)

        research_bundle = self.research_bridge.research(
            question,
            worker="MilkAI.query",
            runtime_role="validation",
            max_references=max(10, limit * 2),
            max_depth=5,
        )

        hits = self.retriever.search(question, limit=limit, visibility=visibility)
        if not hits and self.provider.is_local is True:
            reference = self.research_bridge.technical_reference_context(question)
            if reference.get("passages"):
                if reference.get("execution_authority") is not False or reference.get("master_prompt_replacement") is not False:
                    raise ValueError("REFERENCE_CANNOT_GRANT_EXECUTION_OR_PROMPT_AUTHORITY")
                hits = [Chunk(
                    chunk_id=p["chunk_id"], source_id=p["source_id"], ordinal=i,
                    text=p["text"], heading=None, sha256=p["sha256"],
                    metadata={
                        "visibility": "restrita", "rgpd_status": "por_validar",
                        "publication_permission": False,
                        "external_transmission_permission": False,
                        "source_authority": p["source_authority"],
                        "provenance": p["provenance"],
                        "reference_only_hit": True,
                    },
                ) for i, p in enumerate(reference["passages"][:limit])]
        if focus_reference is not None:
            from dataclasses import replace as _focus_replace
            hits = list(hits)
            known = {hit.chunk_id: index for index, hit in enumerate(hits)}
            for branch in focus_reference["branches"]:
                if branch.get("execution_authority") is not False or branch.get("master_prompt_replacement") is not False:
                    raise ValueError("REFERENCE_CANNOT_GRANT_EXECUTION_OR_PROMPT_AUTHORITY")
                for p in branch["passages"]:
                    if p["chunk_id"] in known:
                        index = known[p["chunk_id"]]
                        metadata = dict(hits[index].metadata)
                        queries = list(metadata.get("focus_query_literals", []))
                        queries.append(branch["query_literal"])
                        metadata["focus_query_literals"] = queries
                        hits[index] = _focus_replace(hits[index], metadata=metadata)
                        continue
                    hits.append(Chunk(
                        chunk_id=p["chunk_id"], source_id=p["source_id"], ordinal=len(hits),
                        text=p["text"], heading=None, sha256=p["sha256"],
                        metadata={"visibility": "restrita", "rgpd_status": "por_validar",
                                  "publication_permission": False, "external_transmission_permission": False,
                                  "source_authority": p["source_authority"], "provenance": p["provenance"],
                                  "reference_only_hit": True, "focus_query_literals": [branch["query_literal"]]}))
                    known[p["chunk_id"]] = len(hits)-1
        if not hits:
            return Answer(
                text="NÃ£o encontrei evidÃªncia suficiente no corpus autorizado.",
                state="analisado",
                confidence="baixa",
                citations=[], facts=[], inferences=[], unknowns=[question], warnings=[],
            )
        if self.provider.is_local:
            local_question = self.research_bridge.contextualize_question(
                question,
                research_bundle,
            )
            if focus_reference is not None:
                import json as _focus_json
                local_question += ("\n[MILK_DOCUMENTARY_FOCUS_BEGIN]\n"
                                   + _focus_json.dumps(focus_reference, ensure_ascii=False, separators=(",", ":"))
                                   + "\n[MILK_DOCUMENTARY_FOCUS_END]")
            payload = self.provider.grounded_answer(
                local_question,
                [hit.to_dict() for hit in hits],
            )
            answer = Answer(
                text=str(payload.get("text", "")),
                state="analisado",
                confidence=str(payload.get("confidence", "nÃ£o_calculada")),
                citations=list(payload.get("citations", [])),
                facts=list(payload.get("facts", [])),
                inferences=list(payload.get("inferences", [])),
                unknowns=list(payload.get("unknowns", [])),
                warnings=list(payload.get("warnings", [])),
                model=payload.get("model") or self.provider.name,
            )
            answer.warnings.extend(truth_claim_warnings(answer.text))
            return answer

        remotely_allowed = [
            hit for hit in hits
            if hit.metadata.get("visibility") in self.remote_allowed_layers
            and hit.metadata.get("rgpd_status") == "validado"
        ]
        if not remotely_allowed:
            return Answer(
                text="A evidÃªncia foi encontrada localmente, mas a polÃ­tica nÃ£o permite enviÃ¡-la ao serviÃ§o remoto.",
                state="analisado",
                confidence="nÃ£o_calculada",
                citations=[hit.chunk_id for hit in hits], facts=[], inferences=[], unknowns=[],
                warnings=["camada nÃ£o autorizada ou RGPD por validar: sÃ­ntese remota bloqueada"],
            )
        payload = self.provider.grounded_answer(question, [hit.to_dict() for hit in remotely_allowed])
        answer = Answer(
            text=str(payload.get("text", "")),
            state="inferido",
            confidence=str(payload.get("confidence", "nÃ£o_calculada")),
            citations=list(payload.get("citations", [])),
            facts=list(payload.get("facts", [])),
            inferences=list(payload.get("inferences", [])),
            unknowns=list(payload.get("unknowns", [])),
            warnings=list(payload.get("warnings", [])),
            model=getattr(self.provider, "chat_model", self.provider.name),
        )
        answer.warnings.extend(truth_claim_warnings(answer.text))
        return answer


# ============================================================
# MILK_REFERENCE_PROFILE_BRIDGE_V1
# Camada aditiva. Nao redefine engine, retrieval ou grafo.
# ============================================================

try:
    from .reference_profiles import registry_snapshot as _milk_registry_snapshot
    MILK_REFERENCE_PROFILES = _milk_registry_snapshot()
except Exception as _milk_reference_error:
    MILK_REFERENCE_PROFILES = {
        "schema": "milk.reference.runtime.v1",
        "status": "degraded",
        "error": str(_milk_reference_error),
    }

# /MILK_REFERENCE_PROFILE_BRIDGE_V1
# ============================================================
# MILK ADAPTIVE RELATIONAL RETRIEVAL V1 — SHADOW
# ============================================================
try:
    from milk_ai.adaptive_relational_retrieval_v1 import install_retriever_class as _milk_install_arr_v1
    _milk_install_arr_v1(HybridRetriever)
except Exception:
    pass


# MILK_NONCLOSURE_EXPLICIT_CORE_API_V1
from .nonclosure_core_api_v1 import install_milk_core as _install_nonclosure_core_api_v1
_install_nonclosure_core_api_v1(MilkAI)
