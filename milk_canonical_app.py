from __future__ import annotations

import datetime as dt
import json
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from milk_ai.episteme_bodger_badger_v1 import deliberate as deliberate_bodger_badger
from milk_ai.integrated_runtime import canonical_root, full_health, identity_boundary
from milk_ai.m1ma_internal.creative_kernel.contracts import CreativeInput
from milk_ai.m1ma_internal.creative_kernel.creative_act import M1MACreativeKernel
from milk_ai.m1ma_internal.memory_query.query_memory import search as memory_search
from milk_ai.provider_adapter import LocalAdapter
from milk_storage_intelligence import storage_status
from production_domain_contracts_v1 import knowledge_coverage, production_domains, toolchain_status


ROOT = canonical_root()
app = FastAPI(
    title="MILK IA — Runtime Canónico Soberano",
    version="2026.10.17-v7-eu",
    description=(
        "Runtime local da MILK IA. Bodger/Badger pertencem à MILK; "
        "M1MA é interno; MAIS e CDP executam em processos separados."
    ),
)


class IngestaoCanalAberto(BaseModel):
    territorio_id: str = Field(..., min_length=1)
    palavra_mundo: str = Field(..., min_length=15)
    consentimento_etico: bool
    author_orcid_eduardo: str = "0009-0007.6892-6570"
    author_orcid_nuno: str = "0009-0009-1781-4020"
    chave_constelacao: str = "00 01 20 27"


class CreativeRequest(BaseModel):
    content: str = Field(..., min_length=1)
    modality: str = "text"
    context: dict[str, Any] = Field(default_factory=dict)
    self_asserted_attributes: dict[str, Any] = Field(default_factory=dict)


class MemoryRequest(BaseModel):
    query: str = Field(..., min_length=2)
    limit: int = Field(default=8, ge=1, le=25)


class BodgerBadgerRequest(BaseModel):
    bodger_context: dict[str, Any]
    badger_test_context: dict[str, Any]
    associations: list[dict[str, Any]]
    counterevidence: list[dict[str, Any]] = Field(default_factory=list)
    rights: list[str] = Field(default_factory=list)
    anomalies: list[str] = Field(default_factory=list)
    perturbations: list[str] = Field(default_factory=list)


class GroundedAnswerRequest(BaseModel):
    question: str = Field(..., min_length=2)
    contexts: list[dict[str, Any]] = Field(default_factory=list)
    channel: Literal["atlas_publico", "dominio_milk", "perfil_publico", "documental"] = "dominio_milk"
    expression_state: Literal["SILENCE"] | None = None


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _wave2_database() -> Path:
    matches = list(ROOT.glob("data/m1ma_cognitive_enrichment_wave2/**/M1MA_MEMORY_WAVE2.sqlite3"))
    if len(matches) != 1:
        raise RuntimeError(f"M1MA_WAVE2_DATABASE_AMBIGUOUS:{len(matches)}")
    return matches[0]


def _ollama_status() -> dict[str, Any]:
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = sorted(
            item.get("name", "") for item in payload.get("models", [])
            if isinstance(item, dict) and item.get("name")
        )
        return {
            "status": "READY",
            "endpoint": "http://127.0.0.1:11434",
            "models": models,
            "llama32_3b_available": "llama3.2:3b" in models,
            "mistral_available": "mistral:latest" in models,
        }
    except (OSError, urllib.error.URLError, json.JSONDecodeError, TimeoutError):
        return {
            "status": "OFFLINE",
            "endpoint": "http://127.0.0.1:11434",
            "models": [],
            "llama32_3b_available": False,
            "mistral_available": False,
        }


@app.get("/")
def root() -> dict[str, Any]:
    identity = identity_boundary()
    return {
        "status": "MILK IA ativa",
        "runtime": "CANONICAL_V7_EU_LOCAL_ONLY",
        "sovereignty": {
            "mode": "LOCAL_ONLY",
            "model_provider": "OLLAMA_LOCAL",
            "external_platform_dependency": False,
            "non_loopback_python_egress": "BLOCKED",
        },
        "identity": {
            "MILK_not_MAIS": identity["milk_is_not_mais"],
            "M1MA_internal": identity["m1ma_internal"],
            "Bodger_Badger_native_MILK": True,
            "CDP_separate": identity["cdp_separate"],
            "CDP_authority_escalation_blocked": identity["cdp_authority_escalation_blocked"],
        },
        "services": {
            "milk": "http://127.0.0.1:18000",
            "mais": "http://127.0.0.1:18001",
            "cdp": "http://127.0.0.1:18002",
            "atlas": "http://127.0.0.1:18003",
            "ollama": "http://127.0.0.1:11434",
        },
        "timestamp": _utc_now(),
    }


@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    result = full_health(ROOT)
    result["local_models"] = _ollama_status()
    result["architecture_boundaries"] = {
        "bodger_badger": "NATIVE_MILK",
        "m1ma": "INTERNAL_MILK",
        "mais": "SEPARATE_RUNTIME",
        "cdp": "SEPARATE_PROTOCOL_RUNTIME",
    }
    result["sovereignty"] = {
        "mode": "LOCAL_ONLY",
        "model_provider": "OLLAMA_LOCAL",
        "external_provider_credentials_loaded": False,
        "non_loopback_python_egress": "BLOCKED",
    }
    return result


@app.get("/api/v1/sovereignty")
def sovereignty() -> dict[str, Any]:
    return {
        "status": "SOVEREIGN_LOCAL_ONLY",
        "model_provider": "OLLAMA_LOCAL",
        "runtime_endpoints": [
            "127.0.0.1:18000",
            "127.0.0.1:18001",
            "127.0.0.1:18002",
            "127.0.0.1:18003",
            "127.0.0.1:11434",
        ],
        "external_provider_credentials_loaded": False,
        "non_loopback_python_egress": "BLOCKED",
        "training": False,
        "reindexing": False,
        "publication": False,
    }


@app.get("/api/v1/milk/storage")
def milk_storage() -> dict[str, Any]:
    """MILK-native, read-only storage diagnosis and governance state."""
    return storage_status(ROOT)


@app.get("/api/v1/architecture")
def architecture() -> dict[str, Any]:
    identity = identity_boundary()
    milk_modules = sorted(p.stem for p in (ROOT / "src/milk_ai").glob("*.py"))
    return {
        "schema": "milk.runtime.architecture.v6",
        "identity": identity,
        "native_milk": {
            "module_count": len(milk_modules),
            "bodger_badger": "ACTIVE_INTERFACE",
            "m1ma": "INTERNAL",
            "modules": milk_modules,
        },
        "separate_systems": {
            "MAIS": {"url": "http://127.0.0.1:18001", "merged_into_milk": False},
            "CDP": {"url": "http://127.0.0.1:18002", "merged_into_milk": False},
        },
        "training": False,
        "reindexing": False,
        "publication": False,
    }


@app.get("/api/v1/milk/models")
def model_status() -> dict[str, Any]:
    return _ollama_status()


@app.get("/api/v1/milk/production/domains")
def production_domain_status() -> dict[str, Any]:
    return {
        "domains": production_domains(ROOT),
        "knowledge": knowledge_coverage(ROOT),
        "toolchain": toolchain_status(ROOT),
    }


@app.post("/api/v1/milk/grounded-answer")
def grounded_answer(request: GroundedAnswerRequest) -> dict[str, Any]:
    adapter = LocalAdapter()
    model = adapter.set_channel(request.channel)
    result = adapter.grounded_answer(
        request.question,
        request.contexts,
        expression_state=request.expression_state,
    )
    return {
        "status": "GROUNDED_RESULT",
        "channel": request.channel,
        "selected_model": model,
        "result": result,
        "publication_authorized": False,
    }


@app.post("/api/v1/milk/bodger-badger")
def bodger_badger(request: BodgerBadgerRequest) -> dict[str, Any]:
    try:
        result = deliberate_bodger_badger(**request.model_dump())
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "status": "PROVISIONAL_DELIBERATION",
        "architecture": "MILK_NATIVE",
        "result": result,
    }


@app.post("/api/v1/m1ma/creative")
def creative(request: CreativeRequest) -> dict[str, Any]:
    result = M1MACreativeKernel().creative_act(
        CreativeInput(
            content=request.content,
            modality=request.modality,
            context=request.context,
            self_asserted_attributes=request.self_asserted_attributes,
        )
    )
    return {"status": "M1MA_CREATIVE_RESULT", "result": result.to_dict()}


@app.post("/api/v1/m1ma/memory/search")
def query_memory(request: MemoryRequest) -> dict[str, Any]:
    database = _wave2_database()
    uri = f"file:{database.as_posix()}?mode=ro&immutable=1"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    try:
        hits = memory_search(connection, request.query, request.limit)
    finally:
        connection.close()
    return {"status": "READ_ONLY", "count": len(hits), "hits": hits}


@app.post("/api/v1/oblequidade/camada-publica/canal-aberto")
def canal_aberto(entrada: IngestaoCanalAberto) -> dict[str, Any]:
    payload = entrada.model_dump()
    checks = {
        "hermeneutica": len(payload["palavra_mundo"].split()) >= 4,
        "consentimento": payload["consentimento_etico"] is True,
        "constelacao": payload["chave_constelacao"] in {"00 01 20 27", "20270000"},
        "autoria": payload["author_orcid_eduardo"] == "0009-0007.6892-6570"
        and payload["author_orcid_nuno"] == "0009-0009-1781-4020",
        "proveniencia": True,
        "acessibilidade": True,
    }
    if not all(checks.values()):
        raise HTTPException(status_code=403, detail={"status": "FALHA_SENTINELA", "checks": checks})
    return {"status": "CONSTELAÇÃO_ATIVA", "checks": checks, "timestamp": _utc_now()}



# MILK_CANONICAL_RUNTIME_RECONCILIATION_V1
from milk_ai.m1ma_capability_federation import registry as m1ma_federation_registry
from milk_ai.runtime_binding_registry import registry as runtime_binding_registry
from milk_ai.retrieval_surfaces import status as retrieval_surfaces_status
from milk_ai.retrieval_surfaces import search_v4b as retrieval_search_v4b
from milk_ai.retrieval_qualification_v1 import qualification as retrieval_qualification
from milk_ai.retrieval_qualification_v1 import choose_strategy as retrieval_choose_strategy
from milk_ai.continuous_quality_sentinel_v1 import status as quality_sentinel_status
from milk_ai.continuous_quality_sentinel_v1 import run_cycle as quality_sentinel_cycle

@app.get("/api/v1/m1ma/capabilities/federated")
def m1ma_capabilities_federated():
    return {
        "status":"READ_ONLY_FEDERATED_CAPABILITIES",
        "automatic_promotion":False,
        "canonical_mutation":False,
        "registry":m1ma_federation_registry(),
    }

@app.get("/api/v1/milk/runtime-bindings")
def milk_runtime_bindings():
    return {
        "status":"RUNTIME_BINDING_EVIDENCE",
        "registry":runtime_binding_registry(),
    }

@app.get("/api/v1/milk/retrieval/surfaces")
def milk_retrieval_surfaces():
    return {
        "status":"READ_ONLY_RETRIEVAL_SURFACES",
        "registry":retrieval_surfaces_status(),
    }

@app.get("/api/v1/milk/retrieval/v4b")
def milk_retrieval_v4b(q: str, limit: int = 8):
    hits=retrieval_search_v4b(q,limit)
    return {
        "status":"READ_ONLY_V4B_RESULT",
        "query":q,
        "count":len(hits),
        "hits":hits,
        "publication_authorized":False,
    }

@app.get("/api/v1/milk/retrieval/qualification")
def milk_retrieval_qualification():
    return retrieval_qualification()

@app.get("/api/v1/milk/retrieval/strategy")
def milk_retrieval_strategy(category: str):
    return retrieval_choose_strategy(category)

@app.get("/api/v1/milk/quality-sentinel")
def milk_quality_sentinel():
    return quality_sentinel_status()

@app.post("/api/v1/milk/quality-sentinel/cycle")
def milk_quality_sentinel_cycle():
    return quality_sentinel_cycle()


# MILK_CANONICAL_ARCHITECTURE_QUALIFICATION_V1
from milk_ai.architecture_qualification_v1 import qualify as architecture_qualification

@app.get("/api/v1/milk/architecture/qualification")
def milk_architecture_qualification():
    return architecture_qualification()


# MILK_HUMAN_GOLD_REVIEW_V1
from milk_ai.retrieval_human_gold_v1 import progress as human_gold_progress
from milk_ai.retrieval_human_gold_v1 import pending as human_gold_pending
from milk_ai.retrieval_human_gold_v1 import submit as human_gold_submit

class HumanGoldGradeRequest(BaseModel):
    query_id: str = Field(..., min_length=1)
    chunk_id: str = Field(..., min_length=1)
    grade: int = Field(..., ge=0, le=3)
    actor: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=3)
    human_approval: bool

@app.get("/api/v1/milk/retrieval/human-gold/progress")
def milk_human_gold_progress():
    return human_gold_progress()

@app.get("/api/v1/milk/retrieval/human-gold/pending")
def milk_human_gold_pending(limit: int = 20):
    return {
        "status":"HUMAN_REVIEW_REQUIRED",
        "items":human_gold_pending(limit),
        "progress":human_gold_progress(),
    }

@app.post("/api/v1/milk/retrieval/human-gold/submit")
def milk_human_gold_submit(request: HumanGoldGradeRequest):
    try:
        return human_gold_submit(**request.model_dump())
    except PermissionError as exc:
        raise HTTPException(status_code=403,detail=str(exc)) from exc
    except (ValueError,KeyError) as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc


# MILK_COGNITIVE_FEDERATION_FABRIC_V1
from milk_ai.cognitive_federation_fabric_v1 import status as cognitive_federation_status
from milk_ai.cognitive_federation_fabric_v1 import federation_cycle as cognitive_federation_cycle
from milk_ai.cognitive_federation_fabric_v1 import cognitive_context as cognitive_federation_context
from milk_ai.cognitive_federation_fabric_v1 import propose_shadow_reconstruction

class CognitiveFederationContextRequest(BaseModel):
    question: str = Field(..., min_length=2)

class CognitiveReconstructionRequest(BaseModel):
    need_id: str = Field(..., min_length=1)
    symptom: str = Field(..., min_length=3)
    suspected_cause: str = Field(..., min_length=3)
    proposed_change: str = Field(..., min_length=3)

@app.get("/api/v1/milk/cognitive-federation/status")
def milk_cognitive_federation_status():
    return cognitive_federation_status()

@app.post("/api/v1/milk/cognitive-federation/cycle")
def milk_cognitive_federation_cycle():
    return cognitive_federation_cycle()

@app.post("/api/v1/milk/cognitive-federation/context")
def milk_cognitive_federation_context(request: CognitiveFederationContextRequest):
    return cognitive_federation_context(request.question)

@app.post("/api/v1/milk/cognitive-federation/reconstruction-proposal")
def milk_cognitive_federation_reconstruction(request: CognitiveReconstructionRequest):
    return propose_shadow_reconstruction(**request.model_dump())
