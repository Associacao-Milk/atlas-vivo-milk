from __future__ import annotations

import datetime as dt
from functools import lru_cache
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from milk_ai.atlas_vivo_fala import AtlasVivoFALA
from milk_ai.atlas_vivo_visual_projection import AtlasVivoVisualProjection
from milk_ai.fala_territorial_binding import FALATerritorialBinding
from milk_ai.integrated_runtime import canonical_root
from production_domain_contracts_v1 import knowledge_coverage, production_domains, toolchain_status
from milk_ai.territorial_relational_memory import TerritorialRelationalMemory


ROOT = canonical_root()
app = FastAPI(
    title="Atlas Vivo MILK — Runtime de Domínio Separado",
    version="2026.10.17-v6",
    description="Runtime territorial e visual do Atlas, separado da produção institucional MILK.",
)


class ConstellationRequest(BaseModel):
    question: str = Field(default="memória território ritual", min_length=1)


@lru_cache(maxsize=1)
def _visual() -> AtlasVivoVisualProjection:
    territorial = TerritorialRelationalMemory(ROOT)
    fala = AtlasVivoFALA(ROOT)
    binding = FALATerritorialBinding(ROOT, territorial, fala)
    return AtlasVivoVisualProjection(ROOT, binding)


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "status": "ATLAS VIVO ativo",
        "runtime": "ATLAS_DOMAIN_CANONICAL_V6",
        "separate_from_milk_institutional_domain": True,
        "managed_by": "MILK",
        "write_back": False,
        "publication_executed": False,
        "timestamp": _utc_now(),
    }


@app.get("/api/v1/atlas/health")
def health() -> dict[str, Any]:
    status = _visual().status()
    return {
        "status": "READY",
        "visual_engine": status,
        "production_domains": production_domains(ROOT),
        "toolchain": toolchain_status(ROOT),
    }


@app.get("/api/v1/atlas/knowledge/coverage")
def coverage() -> dict[str, Any]:
    return knowledge_coverage(ROOT)


@app.post("/api/v1/atlas/visual/constellation")
def constellation(request: ConstellationRequest) -> dict[str, Any]:
    return _visual().constellation(request.question)


@app.get("/api/v1/atlas/visual/territorial")
def territorial() -> dict[str, Any]:
    return _visual().territorial_overview()


@app.get("/api/v1/atlas/production/readiness")
def production_readiness() -> dict[str, Any]:
    domains = production_domains(ROOT)
    tools = toolchain_status(ROOT)
    return {
        "status": "READY_FOR_LOCAL_RUNTIME" if domains["separation_valid"] else "BLOCKED_DOMAIN_COLLISION",
        "domains": domains,
        "toolchain": tools,
        "ptservidor_deploy_ready": False,
        "blocking_requirements": [
            name for name, blocked in {
                "ATLAS_PUBLIC_DOMAIN_UNCONFIGURED": domains["atlas_vivo"]["public_domain"] == "UNCONFIGURED",
                "NODE_DEPENDENCIES_NOT_INSTALLED": not tools["atlas_dependencies_installed"],
                "DEPLOY_CREDENTIALS_NOT_PROVEN": True,
            }.items() if blocked
        ],
        "deployment_executed": False,
    }

