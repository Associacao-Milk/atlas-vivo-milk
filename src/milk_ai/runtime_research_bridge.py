"""MILK Runtime Research Bridge.

Integra a memÃ³ria documental e a memÃ³ria relacional sem as fundir.

CORPUS/RETRIEVAL = evidÃªncia documental.
HYPERGRAPH       = contexto relacional/metodolÃ³gico.
RESEARCH GAP     = ausÃªncia explÃ­cita de evidÃªncia.

NÃ£o aprende automaticamente.
NÃ£o publica.
NÃ£o reescreve fontes.
NÃ£o cria armazenamento de conteÃºdo paralelo.
"""

from __future__ import annotations

import hashlib
import re
import json
import time
import unicodedata
from pathlib import Path
from typing import Any

from .hypergraph import SovereignHypergraph
from .method_repertoire import load_method_repertory
from .deep_relations import load_depth_profiles
from .canoodle_delta import load_canoodle_delta
from .research_context import ResearchContextGate
from .m07_active_mesh import M07ActiveMesh
from .m08_m14_relational_pipeline import M08M14RelationalPipeline
from .m07_multimodal_event import M07MultimodalEventComposer
from .deep_motor_continuity import DeepMotorContinuity
from .territorial_interoperability import TerritorialInteroperabilityStore
from .territorial_relational_memory import TerritorialRelationalMemory
from .atlas_vivo_fala import AtlasVivoFALA
from .fala_territorial_binding import FALATerritorialBinding
from .core_orchestration import CoreOrchestrationLayer
from .cognitive_control_first_class import CognitiveControlFirstClass
from .epistemic_fabric_max import EpistemicFabricMax
from .atlas_vivo_visual_projection import AtlasVivoVisualProjection
from .technical_reference_memory import TechnicalReferenceMemory
from .runtime_state_preflight_v1 import require_runtime_state
import sqlite3 as _technical_sqlite3


_RUNTIME_MARKER = "MILK_RESEARCH_RUNTIME_BRIDGE_V1"


_STOPWORDS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos",
    "e", "em", "um", "uma", "para", "por", "com", "que",
    "como", "no", "na", "nos", "nas", "ao", "aos",
}


def _norm(value: str) -> str:
    return "".join(
        c
        for c in unicodedata.normalize(
            "NFKD",
            str(value).casefold(),
        )
        if not unicodedata.combining(c)
    )


def _tokens(value: str) -> list[str]:
    out = []

    for token in _norm(value).replace(
        "/",
        " ",
    ).replace(
        "_",
        " ",
    ).replace(
        "-",
        " ",
    ).split():
        token = "".join(
            c for c in token
            if c.isalnum()
        )

        if (
            len(token) >= 3
            and token not in _STOPWORDS
        ):
            out.append(token)

    return out


from .sonic_total_art_memory import SonicTotalArtMemory

from .visual_perception_deep_memory import VisualPerceptionDeepMemory

from .relational_creation_image_time_memory import RelationalCreationImageTimeMemory

from .multimodal_event_fusion_max import MultimodalEventFusionMax

from .complexity_sandbox_max import ComplexitySandboxMax

class RuntimeResearchBridge:
    """Contexto relacional bounded antes da sÃ­ntese local."""

    marker = _RUNTIME_MARKER

    def __init__(
        self,
        state_dir: Path,
        *,
        persist_traces: bool = True,
        max_context_chars: int = 7000,
    ):
        self.state_dir = Path(state_dir)
        self.runtime_state_preflight = require_runtime_state(self.state_dir)
        # MILK_CORE_CONSOLIDATION_ORCHESTRATION_MAX_RUNTIME_V1
        self.core_orchestration = CoreOrchestrationLayer(self.state_dir)
        self.persist_traces = persist_traces
        self.max_context_chars = max_context_chars

        self.graph = SovereignHypergraph()

        # RepertÃ³rio existente + Palavra Ritual
        self.repertoire_load = load_method_repertory(
            self.graph
        )

        # Perfis e relaÃ§Ãµes profundas jÃ¡ existentes
        self.depth_load = load_depth_profiles(
            self.graph
        )
        # Existing authorial micelial delta belongs in this same query graph.
        # Adds references and relations; no model, publication or source mutation.
        self.canoodle_load = load_canoodle_delta(self.graph)
        # MILK_VISUAL_PERCEPTION_DEEP_RUNTIME_INIT_V1
        self.visual_perception_deep_memory = VisualPerceptionDeepMemory(
            self.state_dir, self.graph
        )
        # MILK_RELATIONAL_CREATION_IMAGE_TIME_RUNTIME_INIT_V1
        self.relational_creation_image_time_memory = RelationalCreationImageTimeMemory(
            self.state_dir, self.graph
        )
        # MILK_SONIC_TOTAL_ART_RUNTIME_INIT_V1
        self.sonic_total_art_memory = SonicTotalArtMemory(
            self.state_dir, self.graph
        )

        # Gate oficial da prÃ³pria MILK.
        self.gate = ResearchContextGate(
            self.graph,
            retriever=self._graph_retriever,
            relevance_threshold=1.0,
        )

        # M07_ACTIVE_MESH_RUNTIME_V2
        self.m07 = M07ActiveMesh()
        # M08_M14_RELATIONAL_RUNTIME_V1
        self.m08_m14 = M08M14RelationalPipeline(self.state_dir)
        # MULTIMODAL_EVENT_RUNTIME_V1
        self.multimodal_event = M07MultimodalEventComposer(self.m07)
        # MILK_MULTIMODAL_EVENT_FUSION_MAX_RUNTIME_INIT_V1
        self.multimodal_event_fusion_max = MultimodalEventFusionMax(
            self.state_dir, self
        )
        # MILK_COMPLEXITY_SANDBOX_MAX_RUNTIME_INIT_V1
        self.complexity_sandbox_max = ComplexitySandboxMax(
            self.state_dir, self
        )
        # DEEP_MOTOR_CONTINUITY_RUNTIME_V1
        self.deep_motor_continuity = DeepMotorContinuity(self.state_dir)
        # TERRITORIAL_INTEROPERABILITY_RUNTIME_V1
        self.territorial_interoperability = TerritorialInteroperabilityStore(self.state_dir)
        # TERRITORIAL_RELATIONAL_MEMORY_MAX_RUNTIME_V1
        self.territorial_relational_memory = TerritorialRelationalMemory(self.state_dir)
        self.territorial_relational_memory.register_with_runtime(self)
        # ATLAS_VIVO_FALA_MAX_RUNTIME_V1
        self.atlas_vivo_fala = AtlasVivoFALA(self.state_dir)
        self.atlas_vivo_fala.register_with_runtime(self)
        # FALA_TERRITORIAL_BINDING_MAX_RUNTIME_V1
        self.fala_territorial_binding = FALATerritorialBinding(
            self.state_dir,
            self.territorial_relational_memory,
            self.atlas_vivo_fala,
        )
        # ATLAS_VIVO_WEBGL_SOVEREIGN_RUNTIME_V1
        self.atlas_vivo_visual = AtlasVivoVisualProjection(
            self.state_dir,
            self.fala_territorial_binding,
        )
        self.last_bundle = None

        self.trace_dir = (
            self.state_dir
            / "state"
            / "research_runtime"
        )

        if self.persist_traces:
            self.trace_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

    # ----------------------------------------------------------
    # RETRIEVAL HIPERGRÃFICO ABERTO
    # ----------------------------------------------------------

    def _graph_retriever(
        self,
        query: str,
        graph: SovereignHypergraph,
        limit: int,
    ) -> list[tuple[str, float]]:

        q = _norm(query)
        q_tokens = _tokens(query)

        ranked: list[tuple[float, str]] = []

        for node in graph._nodes.values():

            label = _norm(
                node.label or ""
            )

            source = _norm(
                node.source_pointer or ""
            )

            node_id = _norm(
                node.id
            )

            metadata_text = _norm(
                json.dumps(
                    node.metadata or {},
                    ensure_ascii=False,
                    default=str,
                )
            )

            haystack = " ".join(
                (
                    label,
                    source,
                    node_id,
                    metadata_text,
                )
            )

            haystack_tokens = set(re.findall(r"[^\W_]+", haystack))
            label_tokens = set(re.findall(r"[^\W_]+", label))
            score = 0.0

            # CorrespondÃªncia integral:
            # neologismos e termos raros ganham grande prioridade.
            if q and re.search(r"(?<![^\W_])" + re.escape(q) + r"(?![^\W_])", haystack):
                score += 6.0

            matched = {
                token
                for token in q_tokens
                if token in haystack_tokens
            }

            score += float(
                len(matched)
            )

            # Match no rÃ³tulo tem mais forÃ§a que metadata.
            label_matched = {
                token
                for token in q_tokens
                if token in label_tokens
            }

            score += 0.75 * len(
                label_matched
            )

            # NÃ£o selecionar nÃ³s sem qualquer relaÃ§Ã£o lexical.
            if score <= 0.0:
                continue

            ranked.append(
                (
                    score,
                    node.id,
                )
            )

        ranked.sort(
            key=lambda item: (
                item[0],
                item[1],
            ),
            reverse=True,
        )

        return [
            (node_id, score)
            for score, node_id
            in ranked[:limit]
        ]

    # ----------------------------------------------------------
    # PESQUISA
    # ----------------------------------------------------------

    # M07_VISUAL_RUNTIME_BRIDGE_V1
    def analyze_image_path(
        self,
        image_path,
        *,
        caption="",
        metadata=None,
        evidence_refs=None,
    ):
        return self.m07.analyze_image_path(
            image_path,
            caption=caption,
            metadata=metadata,
            evidence_refs=evidence_refs,
        )

    # M07_AUDIO_RUNTIME_BRIDGE_V1
    def analyze_audio_path(
        self,
        audio_path,
        *,
        transcript="",
        declared_voice=False,
        metadata=None,
        evidence_refs=None,
    ):
        return self.m07.analyze_audio_path(
            audio_path,
            transcript=transcript,
            declared_voice=declared_voice,
            metadata=metadata,
            evidence_refs=evidence_refs,
        )

    # MULTIMODAL_M08_M14_RUNTIME_V1
    def _multimodal_deep_pipeline(
        self,
        *,
        question,
        facet_bundle,
        modality,
        source_evidence_ref,
        max_references=12,
        max_depth=5,
    ):
        question = str(
            question or ""
        ).strip()

        if not question:
            return {
                "schema":
                    "milk.multimodal.deep.v1",

                "status":
                    "NO_CONTEXT_ANCHOR",

                "modality":
                    modality,

                "source_evidence_ref":
                    source_evidence_ref,

                "m07_active_mesh":
                    facet_bundle.to_context_dict(),

                "research_reference_ids":
                    [],

                "m08_m14_relational_pipeline":
                    None,

                "reason":
                    (
                        "sem legenda, transcriÃ§Ã£o ou "
                        "research_query explÃ­cita"
                    ),

                "automatic_learning":
                    False,
            }

        research_bundle = self.research(
            question,
            max_references=max_references,
            max_depth=max_depth,
        )

        research_payload = self._context_payload(
            research_bundle
        )

        relational = self.m08_m14.run(
            question=question,
            facet_bundle=facet_bundle,
            research_bundle=research_bundle,
            research_payload=research_payload,
        )

        return {
            "schema":
                "milk.multimodal.deep.v1",

            "status":
                "RELATIONAL_PIPELINE_ACTIVE",

            "modality":
                modality,

            "source_evidence_ref":
                source_evidence_ref,

            "m07_active_mesh":
                facet_bundle.to_context_dict(),

            "research_reference_ids": [
                ref.id
                for ref
                in research_bundle.references
            ],

            "research_gap":
                (
                    research_bundle.research_gap
                    is not None
                ),

            "m08_m14_relational_pipeline":
                relational,

            "contract": {
                "source_primary_immutable":
                    True,

                "context_anchor_required":
                    True,

                "non_equivalence":
                    True,

                "no_identity_inference":
                    True,

                "no_emotion_inference":
                    True,

                "no_depth_score":
                    True,

                "dopafania_not_auto_claimed":
                    True,

                "M15_requires_human_gesture":
                    True,

                "automatic_learning":
                    False,
            },
        }


    def analyze_image_relational_path(
        self,
        image_path,
        *,
        caption="",
        research_query="",
        metadata=None,
        evidence_refs=None,
        max_references=12,
        max_depth=5,
    ):
        bundle, inspection = (
            self.analyze_image_path(
                image_path,
                caption=caption,
                metadata=metadata,
                evidence_refs=evidence_refs,
            )
        )

        question = (
            str(research_query).strip()
            or str(caption).strip()
        )

        result = (
            self._multimodal_deep_pipeline(
                question=question,
                facet_bundle=bundle,
                modality="image",
                source_evidence_ref=
                    inspection["evidence_ref"],
                max_references=max_references,
                max_depth=max_depth,
            )
        )

        result["visual_observation"] = (
            inspection
        )

        return result


    def analyze_audio_relational_path(
        self,
        audio_path,
        *,
        transcript="",
        research_query="",
        declared_voice=False,
        metadata=None,
        evidence_refs=None,
        max_references=12,
        max_depth=5,
    ):
        bundle, inspection = (
            self.analyze_audio_path(
                audio_path,
                transcript=transcript,
                declared_voice=declared_voice,
                metadata=metadata,
                evidence_refs=evidence_refs,
            )
        )

        question = (
            str(research_query).strip()
            or str(transcript).strip()
        )

        result = (
            self._multimodal_deep_pipeline(
                question=question,
                facet_bundle=bundle,
                modality="audio",
                source_evidence_ref=
                    inspection["evidence_ref"],
                max_references=max_references,
                max_depth=max_depth,
            )
        )

        result["acoustic_observation"] = (
            inspection
        )

        return result


    def analyze_multimodal_event(
        self,
        *,
        text="",
        image_path=None,
        image_caption="",
        audio_path=None,
        transcript="",
        declared_voice=False,
        research_query="",
        metadata=None,
        max_references=12,
        max_depth=5,
    ):
        """Um acontecimento; fontes preservadas separadamente."""

        metadata = dict(
            metadata or {}
        )

        source_bundles = {}
        source_observations = {}

        # ---------------- TEXT ----------------

        if str(text).strip():

            text_ref = (
                self.multimodal_event
                .text_evidence_ref(
                    str(text)
                )
            )

            text_bundle = self.m07.analyze(
                str(text),
                modalities=["text"],
                metadata=metadata,
                evidence_refs=[
                    text_ref
                ],
            )

            source_bundles[
                "text"
            ] = text_bundle

            source_observations[
                "text"
            ] = {
                "evidence_ref":
                    text_ref,

                "source_modified":
                    False,
            }

        # ---------------- IMAGE ----------------

        if image_path is not None:

            image_bundle, image_info = (
                self.m07.analyze_image_path(
                    image_path,
                    caption=str(
                        image_caption or ""
                    ),
                    metadata=metadata,
                )
            )

            source_bundles[
                "image"
            ] = image_bundle

            source_observations[
                "image"
            ] = image_info

        # ---------------- AUDIO ----------------

        if audio_path is not None:

            audio_bundle, audio_info = (
                self.m07.analyze_audio_path(
                    audio_path,
                    transcript=str(
                        transcript or ""
                    ),
                    declared_voice=
                        declared_voice,
                    metadata=metadata,
                )
            )

            source_bundles[
                "audio"
            ] = audio_bundle

            source_observations[
                "audio"
            ] = audio_info

        if not source_bundles:
            raise ValueError(
                "Nenhuma fonte multimodal fornecida."
            )

        context_anchor = (
            str(research_query).strip()
            or str(text).strip()
            or str(image_caption).strip()
            or str(transcript).strip()
        )

        fused = self.multimodal_event.fuse(
            source_bundles,
            context_anchor=context_anchor,
        )

        cross_relations = (
            self.multimodal_event
            .cross_modal_relations(
                source_bundles,
                context_anchor=context_anchor,
            )
        )

        compact_sources = {
            name:
                bundle.to_context_dict()
            for name, bundle
            in source_bundles.items()
        }

        # Sem Ã¢ncora textual/contextual:
        # percepÃ§Ã£o continua vÃ¡lida,
        # mas nÃ£o abrimos M08-M14.
        if not context_anchor:

            return {
                "schema":
                    "milk.multimodal.event.v1",

                "status":
                    "PERCEPTION_ONLY_NO_CONTEXT_ANCHOR",

                "event_id":
                    fused.event_id,

                "source_modalities":
                    sorted(
                        source_bundles
                    ),

                "source_bundles":
                    compact_sources,

                "source_observations":
                    source_observations,

                "fused_m07":
                    fused.to_context_dict(),

                "cross_modal_relations":
                    [],

                "m08_m14_relational_pipeline":
                    None,

                "automatic_learning":
                    False,
            }

        research_bundle = self.research(
            context_anchor,
            max_references=max_references,
            max_depth=max_depth,
        )

        research_payload = self._context_payload(
            research_bundle
        )

        deep = self.m08_m14.run(
            question=context_anchor,
            facet_bundle=fused,
            research_bundle=research_bundle,
            research_payload=research_payload,
        )

        return {
            "schema":
                "milk.multimodal.event.v1",

            "status":
                "MULTIMODAL_EVENT_ACTIVE",

            "event_id":
                fused.event_id,

            "source_modalities":
                sorted(
                    source_bundles
                ),

            "source_bundles":
                compact_sources,

            "source_observations":
                source_observations,

            "fused_m07":
                fused.to_context_dict(),

            "cross_modal_relations":
                cross_relations,

            "research_reference_ids": [
                ref.id
                for ref
                in research_bundle.references
            ],

            "m08_m14_relational_pipeline":
                deep,

            "contract": {
                "sources_remain_distinct":
                    True,

                "cross_modal_non_equivalence":
                    True,

                "context_anchor_required_for_deep":
                    True,

                "source_primary_immutable":
                    True,

                "no_identity_inference":
                    True,

                "no_emotion_inference":
                    True,

                "no_depth_score":
                    True,

                "dopafania_not_auto_claimed":
                    True,

                "M15_requires_human_gesture":
                    True,

                "automatic_learning":
                    False,
            },
        }


    def lookup_territorial_interoperability(
        self,
        entity_id,
        *,
        purpose="",
        human_authorized=False,
    ):
        return self.territorial_relational_memory.governed_lookup(
            entity_id,
            purpose=purpose,
            human_authorized=human_authorized,
        )

    def atlas_vivo_contribution_gate(self, contribution, *, human_review=False, community_review=False, rights_ok=False):
        return self.atlas_vivo_fala.contribution_gate(
            contribution,
            human_review=human_review,
            community_review=community_review,
            rights_ok=rights_ok,
        )

    def atlas_vivo_export_readiness(self, contribution, *, human_approved=False):
        return self.atlas_vivo_fala.export_readiness(
            contribution,
            human_approved=human_approved,
        )

    def atlas_vivo_territorial_projection(self, question):
        return self.fala_territorial_binding.webgl_projection(question)

    def research(
        self,
        question: str,
        *,
        worker: str = "MilkAI.query",
        runtime_role: str = "validation",
        max_references: int = 12,
        max_depth: int = 5,
    ):

        task_id = (
            "runtime:"
            + hashlib.sha256(
                (
                    question
                    + "|"
                    + str(time.time_ns())
                ).encode(
                    "utf-8"
                )
            ).hexdigest()[:16]
        )

        bundle = self.gate.research(
            task_id=task_id,
            query=question,
            worker=worker,
            runtime_role=runtime_role,
            max_references=max_references,
            max_depth=max_depth,
            require_human_validation=False,
        )

        self.last_bundle = bundle

        if self.persist_traces:
            self._persist_trace(
                question,
                bundle,
            )

        return bundle

    # ----------------------------------------------------------
    # PRIVACIDADE / PROVENIÃŠNCIA
    # ----------------------------------------------------------

    def _persist_trace(
        self,
        question: str,
        bundle,
    ) -> None:

        # NÃ£o persistir a pergunta integral automaticamente.
        record = {
            "schema":
                "milk.runtime.research.trace.v1",

            "question_sha256":
                hashlib.sha256(
                    question.encode(
                        "utf-8"
                    )
                ).hexdigest(),

            "bundle_id":
                bundle.bundle_id,

            "trace_id":
                bundle.trace_id,

            "reference_ids": [
                ref.id
                for ref in bundle.references
            ],

            "source_pointers": [
                ref.source_pointer
                for ref in bundle.references
                if ref.source_pointer
            ],

            "graph_paths":
                bundle.graph_paths,

            "method_nodes":
                bundle.method_nodes,

            "contradiction_count":
                len(bundle.contradictions),

            "research_gap_id": (
                bundle.research_gap.id
                if bundle.research_gap
                else None
            ),

            "has_research_context":
                bundle.has_research_context,

            "created_at":
                bundle.created_at,
        }

        path = (
            self.trace_dir
            / "research_traces.jsonl"
        )

        with path.open(
            "a",
            encoding="utf-8",
        ) as handle:
            handle.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )

    # ----------------------------------------------------------
    # CONTEXTO PROFUNDO
    # ----------------------------------------------------------

    def _context_payload(
        self,
        bundle,
    ) -> dict[str, Any]:

        references = [
            ref.to_dict()
            for ref in bundle.references
        ]

        deep_relations = []
        depth_profiles = []

        seen_relations = set()

        for ref in bundle.references:

            node = self.graph.get_node(
                ref.id
            )

            if node is None:
                continue

            profile = (
                node.metadata or {}
            ).get(
                "depth_profile"
            )

            if profile:
                depth_profiles.append({
                    "node_id": node.id,
                    "profile": profile,
                })

            # RelaÃ§Ãµes profundas prÃ³ximas da referÃªncia.
            for edge, neighbour in self.graph.neighbors(
                node.id
            ):
                metadata = edge.metadata or {}

                deep = metadata.get(
                    "deep_relation"
                )

                non_equivalence = metadata.get(
                    "non_equivalence"
                )

                if not deep and not non_equivalence:
                    continue

                if edge.id in seen_relations:
                    continue

                seen_relations.add(
                    edge.id
                )

                deep_relations.append({
                    "edge_id": edge.id,
                    "source": edge.source,
                    "target": edge.target,
                    "type": edge.edge_type,
                    "deep_relation": deep,
                    "non_equivalence":
                        non_equivalence,
                })

                if len(deep_relations) >= 12:
                    break

            if len(deep_relations) >= 12:
                break

        return {
            "schema":
                "milk.runtime.research.context.v1",

            "epistemic_contract": {
                "documentary_hits_are_evidence":
                    True,

                "graph_is_relational_context":
                    True,

                "relation_is_not_equivalence":
                    True,

                "contradictions_must_remain_visible":
                    True,

                "research_gap_is_valid_outcome":
                    True,

                "do_not_invent_missing_evidence":
                    True,

                "do_not_convert_depth_to_score":
                    True,

                "do_not_infer_identity":
                    True,

                "do_not_claim_dopamine_measurement":
                    True,

                "new_relation_does_not_close_prior_possibilities":
                    True,
            },

            "references":
                references,

            "graph_paths":
                bundle.graph_paths,

            "method_nodes":
                bundle.method_nodes,

            "contradictions":
                bundle.contradictions,

            "deep_relations":
                deep_relations,

            "depth_profiles":
                depth_profiles,

            "research_gap": (
                {
                    "id":
                        bundle.research_gap.id,

                    "missing_evidence":
                        bundle.research_gap.missing_evidence,

                    "possible_next_steps":
                        bundle.research_gap.possible_next_steps,

                    "confidence":
                        bundle.research_gap.confidence,
                }
                if bundle.research_gap
                else None
            ),
        }

    def technical_reference_context(self, question: str) -> dict:
        """Read attributed technical sources without replacing any engine or prompt."""
        binding = self.state_dir / "data" / "milk_technical_reference_memory" / "MEMORY_BINDING.json"
        if not binding.exists():
            return {"state": "REFERENCE_BINDING_NOT_CONFIGURED", "query_literal": question,
                    "execution_authority": False, "master_prompt_replacement": False}
        try:
            memory = TechnicalReferenceMemory(binding.resolve(strict=True))
            result = memory.context_for(question, limit=2, match="ANY")
            result["additional_passages_available_via_native_pagination"] = result["next_offset"] is not None
            result["source_certification_claims_are_not_adopted_as_runtime_proof"] = True
            return result
        except (ValueError, OSError, KeyError, TypeError, _technical_sqlite3.Error) as error:
            return {"state": "REFERENCE_ERROR_PRESERVED", "query_literal": question,
                    "error_type": type(error).__name__, "execution_authority": False,
                    "master_prompt_replacement": False}

    def technical_reference_focus_context(self, question: str, focus_queries) -> dict:
        """Keep literal caller-selected topics separate from full-context retrieval."""
        if not isinstance(question, str):
            raise TypeError("LITERAL_QUESTION_REQUIRED")
        if not isinstance(focus_queries, (tuple, list)) or len(focus_queries) > 16:
            raise ValueError("EXPLICIT_FOCUS_SEQUENCE_REQUIRED_MAX_16")
        if any(not isinstance(query, str) for query in focus_queries):
            raise TypeError("LITERAL_FOCUS_REQUIRED")
        queries = tuple(focus_queries)
        binding = self.state_dir / "data" / "milk_technical_reference_memory" / "MEMORY_BINDING.json"
        result = {
            "schema": "milk.documentary.explicit_focus.v1",
            "original_question": question,
            "original_question_sha256": hashlib.sha256(question.encode("utf-8")).hexdigest(),
            "focus_queries_literal": list(queries), "branches": [],
            "full_context_replaced": False, "automatic_query_rewriting": False,
            "lexical_match_is_not_understanding": True,
            "execution_authority": False, "publication_permission": False,
            "master_prompt_replacement": False, "weights_changed": False,
        }
        if not binding.exists():
            result["state"] = "REFERENCE_BINDING_NOT_CONFIGURED"
            return result
        try:
            memory = TechnicalReferenceMemory(binding.resolve(strict=True))
            for query in queries:
                branch = memory.context_for(query, limit=2, match="ALL")
                branch["additional_passages_available_via_native_pagination"] = branch["next_offset"] is not None
                branch["source_certification_claims_are_not_adopted_as_runtime_proof"] = True
                result["branches"].append(branch)
            result["state"] = "EXPLICIT_DOCUMENTARY_BRANCHES_PRESERVED"
        except (ValueError, OSError, KeyError, TypeError, _technical_sqlite3.Error) as error:
            result["state"] = "REFERENCE_ERROR_PRESERVED"
            result["error_type"] = type(error).__name__
        return result

    def contextualize_question_with_focus(self, question: str, bundle, *, focus_queries) -> str:
        """Extend the complete installed wrapper chain without altering its contract."""
        focus = self.technical_reference_focus_context(question, focus_queries)
        context = self.contextualize_question(question, bundle)
        return (context + "\n[MILK_DOCUMENTARY_FOCUS_BEGIN]\n"
                + json.dumps(focus, ensure_ascii=False, separators=(",", ":"))
                + "\n[MILK_DOCUMENTARY_FOCUS_END]")

    def contextualize_question(
        self,
        question: str,
        bundle,
    ) -> str:
        """Anexa contexto relacional Ã  sÃ­ntese LOCAL.

        O contexto nÃ£o se apresenta como facto documental.
        """

        payload = self._context_payload(
            bundle
        )

        facet_bundle = self.m07.analyze(
            question,
            modalities=["text"],
            metadata={
                "runtime_source": "MilkAI.query",
            },
            evidence_refs=[
                ref.id
                for ref in bundle.references
            ],
        )

        # M07 vem primeiro para nÃ£o ser perdido
        # em qualquer reduÃ§Ã£o de contexto.
        payload = {
            "m07_active_mesh":
                facet_bundle.to_context_dict(),
            **payload,
        }

        payload["deep_motor_continuity"] = (
            self.deep_motor_continuity.context_for(question)
        )

        payload["territorial_relational_memory"] = (
            self.territorial_relational_memory.context_for(question)
        )

        payload["atlas_vivo_fala"] = (
            self.atlas_vivo_fala.context_for(question)
        )

        payload["fala_territorial_binding"] = (
            self.fala_territorial_binding.context_for(question)
        )

        payload["core_orchestration"] = self.core_orchestration.context_for(question)

        # MILK_COGNITIVE_CONTROL_FIRST_CLASS_MAX_RUNTIME_V1
        if not hasattr(self, "cognitive_control_first_class"):
            self.cognitive_control_first_class = CognitiveControlFirstClass(self.state_dir, self)
        payload["cognitive_control_first_class"] = self.cognitive_control_first_class.context_for(question)

        # MILK_EPISTEMIC_FABRIC_MAX_RUNTIME_V1
        if not hasattr(self, "epistemic_fabric_max"):
            self.epistemic_fabric_max = EpistemicFabricMax(self.state_dir, self)
        payload["epistemic_fabric"] = self.epistemic_fabric_max.context_for(question)

        # MILK_SONIC_TOTAL_ART_CONTEXT_V1
        payload["sonic_total_art"] = self.sonic_total_art_memory.context_for(question)

        # MILK_VISUAL_PERCEPTION_DEEP_CONTEXT_V1
        payload["visual_perception_deep"] = self.visual_perception_deep_memory.context_for(question)

        # MILK_RELATIONAL_CREATION_IMAGE_TIME_CONTEXT_V1
        payload["relational_creation_image_time"] = self.relational_creation_image_time_memory.context_for(question)

        # MILK_MULTIMODAL_EVENT_FUSION_MAX_CONTEXT_V1
        payload["multimodal_event_fusion_max"] = self.multimodal_event_fusion_max.context_for(question)

        # MILK_COMPLEXITY_SANDBOX_MAX_CONTEXT_V1
        payload["complexity_sandbox_max"] = self.complexity_sandbox_max.context_for(question)

        payload["technical_reference_memory"] = self.technical_reference_context(question)

        relational_pipeline = self.m08_m14.run(
            question=question,
            facet_bundle=facet_bundle,
            research_bundle=bundle,
            research_payload=payload,
        )

        payload = {
            "m07_active_mesh":
                payload.get("m07_active_mesh"),
            "m08_m14_relational_pipeline":
                relational_pipeline,
            **{
                key: value
                for key, value
                in payload.items()
                if key != "m07_active_mesh"
            },
        }

        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        )

        if len(encoded) > self.max_context_chars:
            compact = {
                "technical_reference_memory": payload.get("technical_reference_memory"),
                "m07_active_mesh":
                    payload.get("m07_active_mesh"),
                "m08_m14_relational_pipeline":
                    payload.get(
                        "m08_m14_relational_pipeline"
                    ),
                "deep_motor_continuity":
                    payload.get("deep_motor_continuity"),
                "territorial_relational_memory":
                    payload.get("territorial_relational_memory"),
                "atlas_vivo_fala":
                    payload.get("atlas_vivo_fala"),
                "fala_territorial_binding":
                    payload.get("fala_territorial_binding"),

                "core_orchestration":

                    payload.get("core_orchestration"),


                "cognitive_control_first_class":


                    payload.get("cognitive_control_first_class"),



                "epistemic_fabric":



                    payload.get("epistemic_fabric"),




                "sonic_total_art":




                    payload.get("sonic_total_art"),





                "visual_perception_deep":





                    payload.get("visual_perception_deep"),






                "relational_creation_image_time":






                    payload.get("relational_creation_image_time"),







                "multimodal_event_fusion_max":







                    payload.get("multimodal_event_fusion_max"),








                "complexity_sandbox_max":








                    payload.get("complexity_sandbox_max"),
                "epistemic_contract":
                    payload.get("epistemic_contract"),
                "research_gap":
                    payload.get("research_gap"),
                "reference_ids": [
                    ref.get("id")
                    for ref in payload.get(
                        "references",
                        [],
                    )[:12]
                ],
                "graph_paths":
                    payload.get(
                        "graph_paths",
                        [],
                    )[:8],
                "_bounded": True,
            }

            encoded = json.dumps(
                compact,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            )

        return (
            question
            + "\n\n"
            + "[MILK_RESEARCH_CONTEXT_BEGIN]\n"
            + "Este bloco Ã© contexto relacional interno da MILK. "
              "NÃ£o o trate como substituto das fontes documentais. "
              "Preserve contradiÃ§Ãµes, proveniÃªncia, incerteza e "
              "nÃ£o-equivalÃªncia. Um ResearchGap deve permanecer "
              "um nÃ£o-saber explÃ­cito.\n"
            + encoded
            + "\n[MILK_RESEARCH_CONTEXT_END]"
        )

    # ----------------------------------------------------------
    # OBSERVABILIDADE
    # ----------------------------------------------------------

    def stats(self) -> dict[str, Any]:
        return {
            "marker": self.marker,
            "graph": self.graph.stats(),
            "gate": self.gate.metrics(),
            "repertoire_load":
                self.repertoire_load,
            "depth_load":
                self.depth_load,
            "canoodle_load": self.canoodle_load,
            "automatic_learning":
                False,
            "network_required":
                False,
        }

# === MILK COGNITIVE ECOLOGY NEURAL RELATIONAL MAX BEGIN ===
from milk_ai.cognitive_ecology_neural_relational_max import install_runtime_bridge as _milk_install_cognitive_ecology_neural_relational_max
_milk_install_cognitive_ecology_neural_relational_max(RuntimeResearchBridge)
# === MILK COGNITIVE ECOLOGY NEURAL RELATIONAL MAX END ===


# === MILK BOUNDED NEURAL SELECTOR BEGIN ===
from milk_ai.cognitive_ecology_bounded_augmentation import install_runtime_bridge as _milk_install_bounded_neural_selector
_milk_install_bounded_neural_selector(RuntimeResearchBridge)
# === MILK BOUNDED NEURAL SELECTOR END ===



# === MILK HIGH VALUE EXPERIENCE CAPTURE V1 BEGIN ===
from milk_ai.cognitive_experience_capture import install_runtime_bridge as _milk_install_high_value_capture
_milk_install_high_value_capture(RuntimeResearchBridge)
# === MILK HIGH VALUE EXPERIENCE CAPTURE V1 END ===

# === MILK EPISODIC RESIDUAL RUNTIME V1 BEGIN ===
from milk_ai.episodic_residual_runtime import install_runtime_bridge as _milk_install_episodic_residual_runtime
_milk_install_episodic_residual_runtime(RuntimeResearchBridge)
# === MILK EPISODIC RESIDUAL RUNTIME V1 END ===

# === MILK PERSISTENT COGNITIVE MEMORY V1 BEGIN ===
from milk_ai.persistent_cognitive_memory import install_runtime_bridge as _milk_install_persistent_cognitive_memory
_milk_install_persistent_cognitive_memory(RuntimeResearchBridge)
# === MILK PERSISTENT COGNITIVE MEMORY V1 END ===

# === MILK EPISTEMIC RISK FABRIC V1 BEGIN ===
from milk_ai.epistemic_risk_fabric import install_runtime_bridge as _milk_install_epistemic_risk_fabric
_milk_install_epistemic_risk_fabric(RuntimeResearchBridge)
# === MILK EPISTEMIC RISK FABRIC V1 END ===

# === MILK CAPABILITY ORCHESTRATOR V1 BEGIN ===
from milk_ai.capability_orchestrator import install_runtime_bridge as _milk_install_capability_orchestrator
_milk_install_capability_orchestrator(RuntimeResearchBridge)
# === MILK CAPABILITY ORCHESTRATOR V1 END ===

# === MILK EPISTEMIC SPECIALISTS V1 BEGIN ===
from milk_ai.epistemic_specialists_v1 import install_runtime_bridge as _milk_install_epistemic_specialists_v1
_milk_install_epistemic_specialists_v1(RuntimeResearchBridge)
# === MILK EPISTEMIC SPECIALISTS V1 END ===

# === MILK TEMPORAL NEURAL SHADOW V1 BEGIN ===
from milk_ai.temporal_neural_shadow import install_runtime_bridge as _milk_install_temporal_neural_shadow_v1
_milk_install_temporal_neural_shadow_v1(RuntimeResearchBridge)
# === MILK TEMPORAL NEURAL SHADOW V1 END ===

# === MILK RELATIONAL PROVENANCE EVIDENCE FABRIC V1 BEGIN ===
from milk_ai.relational_provenance_evidence_fabric import install_runtime_bridge as _milk_install_relational_provenance_evidence_fabric_v1
_milk_install_relational_provenance_evidence_fabric_v1(RuntimeResearchBridge)
# === MILK RELATIONAL PROVENANCE EVIDENCE FABRIC V1 END ===

# === MILK SPECIALIST NEURAL COUNCIL V1 BEGIN ===
from milk_ai.specialist_neural_council import install_runtime_bridge as _milk_install_specialist_neural_council_v1
_milk_install_specialist_neural_council_v1(RuntimeResearchBridge)
# === MILK SPECIALIST NEURAL COUNCIL V1 END ===

# === MILK PARETO META ROUTER SHADOW V1 BEGIN ===
from milk_ai.pareto_meta_router_shadow import install_runtime_bridge as _milk_install_pareto_meta_router_shadow_v1
_milk_install_pareto_meta_router_shadow_v1(RuntimeResearchBridge)
# === MILK PARETO META ROUTER SHADOW V1 END ===

# === MILK RUNTIME RANKING BUS V1 BEGIN ===
from milk_ai.runtime_ranking_bus import install_runtime_bridge as _milk_install_runtime_ranking_bus_v1
_milk_install_runtime_ranking_bus_v1(RuntimeResearchBridge)
# === MILK RUNTIME RANKING BUS V1 END ===

# === MILK COGNITIVE TRACE V1 BEGIN ===
from milk_ai.cognitive_trace import install_runtime_bridge as _milk_install_cognitive_trace_v1
_milk_install_cognitive_trace_v1(RuntimeResearchBridge)
# === MILK COGNITIVE TRACE V1 END ===

# === MILK GOVERNED ACTION EXECUTOR V1 BEGIN ===
from milk_ai.governed_action_executor import install_runtime_bridge as _milk_install_governed_action_executor_v1
_milk_install_governed_action_executor_v1(RuntimeResearchBridge)
# === MILK GOVERNED ACTION EXECUTOR V1 END ===


# ============================================================
# MILK NEW-METHOD DOMAIN SPECIALIST SHADOW V1
# Domain Gate + Residual-8 observability only.
# No ranking authority.
# ============================================================

from milk_ai.new_method_domain_specialist_shadow import (
    install_runtime_bridge
    as _install_new_method_domain_specialist_shadow_v1,
)

_install_new_method_domain_specialist_shadow_v1(
    RuntimeResearchBridge
)



# MILK NEW_METHOD_8 COUNCIL ADAPTER V1
from milk_ai.new_method_council_adapter_v1 import (
    install_runtime_bridge as _install_new_method_council_adapter_v1,
)
_install_new_method_council_adapter_v1(RuntimeResearchBridge)


# MILK NEW_METHOD_8 META-ROUTER SHADOW V1
from milk_ai.new_method_meta_router_shadow_v1 import (
    install_runtime_bridge as _install_new_method_meta_router_shadow_v1,
)
_install_new_method_meta_router_shadow_v1(RuntimeResearchBridge)


# MILK NEW_METHOD_8 BAND AUTHORITY V1
from milk_ai.new_method_band_authority_v1 import (
    install_runtime_bridge as _install_new_method_band_authority_v1,
)
_install_new_method_band_authority_v1(RuntimeResearchBridge)

# ============================================================
# MILK MAXIMIZATION FABRIC V1 — ADVISORY ONLY
# ============================================================
from milk_ai.maximization_fabric_v1 import (
    install_runtime_bridge as _install_maximization_fabric_v1,
)
_install_maximization_fabric_v1(RuntimeResearchBridge)


# ============================================================
# MILK RELATIONAL DIVERSITY NERVOUS SYSTEM V1 — SHADOW
# ============================================================
from milk_ai.relational_diversity_nervous_system_v1 import (
    install_runtime_bridge as _install_relational_diversity_nervous_system_v1,
)
_install_relational_diversity_nervous_system_v1(RuntimeResearchBridge)

# === MAIS PRIMACY SHADOW BRIDGE V18 ===
def mais_primacy_shadow_review_v18(event):
    """Optional MAIS shadow review. Default runtime behavior is unchanged."""
    from milk_ai.mais_runtime_activation_contract_v16 import enabled as _mais_enabled
    if not _mais_enabled():
        return {
            "decision": "BYPASS_DISABLED",
            "shadow_enabled": False,
            "production_authority": False
        }
    from milk_ai.mais_runtime_shadow_service_v16 import review as _mais_review
    return _mais_review(event)
# === END MAIS PRIMACY SHADOW BRIDGE V18 ===


# MILK_CREATIVE_ENGINEERING_ADDITIVE_NATIVE_FACTORY_V1
from .creative_engineering import install_runtime_bridge as _install_creative_engineering_v1
_install_creative_engineering_v1(RuntimeResearchBridge)


# MILK_NONCLOSURE_ENGINE_V2_ADDITIVE_FACTORY
from .nonclosure_engine_v2 import install_runtime_bridge as _install_nonclosure_engine_v2
_install_nonclosure_engine_v2(RuntimeResearchBridge)


# MILK_NONCLOSURE_PERSISTENT_STORE_V1_ADDITIVE_FACTORY
from .nonclosure_store_v1 import install_runtime_bridge as _install_nonclosure_store_v1
_install_nonclosure_store_v1(RuntimeResearchBridge)

# MILK_EPISTEME_BODGER_BADGER_V1_ADDITIVE_FACTORY
from .episteme_bodger_badger_v1 import install_runtime_bridge as _install_bodger_badger_v1
_install_bodger_badger_v1(RuntimeResearchBridge)


# MILK_EPISTEMIC_CELL_V1_ADDITIVE_FACTORY
from .epistemic_cell_v1 import install_runtime_bridge as _install_epistemic_cell_v1
_install_epistemic_cell_v1(RuntimeResearchBridge)

