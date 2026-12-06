from __future__ import annotations

import ast
import datetime as dt
import importlib
import json
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from milk_ai.integrated_runtime import canonical_root
from milk_ai.mais_hypermultiaxial_self_audit_v6 import AXES
from milk_ai.mais_sovereign_difference_guard_v26b import (
    SovereignDifferenceGuard,
    invariant_registry,
    source_registry,
)
from milk_mais_extension.cip import OPERATIONS, route
from milk_mais_extension.domains import DOMAINS, inspect as inspect_domain
from milk_mais_extension.evidence_boundary import evaluate as evaluate_evidence


ROOT = canonical_root()
app = FastAPI(
    title="MAIS — Runtime Canónico Governado",
    version="2026.10.17-v6",
    description="Runtime autónomo do sistema MAIS, interoperável com a MILK através do CDP.",
)


class ReviewRequest(BaseModel):
    event: dict[str, Any]


class DomainRequest(BaseModel):
    domain: Literal[
        "institutional", "territorial", "context", "portuguese_interop",
        "cultural_scientific", "ethical_equity", "operational_security"
    ]
    record: dict[str, Any]


class DifferenceRequest(BaseModel):
    proposal: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class RouteRequest(BaseModel):
    operation: str


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _context_expansion() -> dict[str, Any]:
    path = ROOT / "data" / "mais_context_expansion_v34" / "MAIS_CONTEXT_EXPANSION_V34.json"
    if not path.exists():
        return {
            "loaded": False,
            "path": str(path),
            "schema": None,
            "context_expansion_enabled": False,
            "neural_weights_modified": False,
            "training_authority": False,
        }
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return {
        "loaded": True,
        "path": str(path),
        "schema": data.get("schema"),
        "source_primary": data.get("source_primary"),
        "context_expansion_enabled": bool(data.get("context_expansion_enabled")),
        "neural_weights_modified": bool(data.get("neural_weights_modified")),
        "training_authority": bool(data.get("training_authority")),
        "production_authority": bool(data.get("production_authority")),
        "graph_mutation_authority": bool(data.get("graph_mutation_authority")),
        "retrieval_weights": data.get("retrieval_weights", {}),
        "functional_families": data.get("functional_families", []),
        "high_value_capabilities": data.get("high_value_capabilities", []),
        "invariants": data.get("invariants", []),
        "evidence": data.get("evidence", {}),
    }


def _module_inventory() -> dict[str, Any]:
    extension_dir = ROOT / "src/milk_mais_extension"
    native_dir = ROOT / "src/milk_ai"
    extension = sorted(extension_dir.glob("*.py"))
    native = sorted(native_dir.glob("mais_*.py"))
    bridge = sorted(native_dir.glob("milk_mais_*.py"))
    parse_failures: list[dict[str, Any]] = []
    for path in [*extension, *native, *bridge]:
        try:
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        except SyntaxError as exc:
            parse_failures.append({"path": str(path), "line": exc.lineno, "error": exc.msg})
    import_failures: list[dict[str, str]] = []
    for path in extension:
        name = "milk_mais_extension" if path.stem == "__init__" else f"milk_mais_extension.{path.stem}"
        try:
            importlib.import_module(name)
        except Exception as exc:
            import_failures.append({"module": name, "error": f"{type(exc).__name__}: {exc}"})
    return {
        "extension_modules": len(extension),
        "native_mais_modules": len(native),
        "milk_mais_bridge_modules": len(bridge),
        "python_modules_total": len(extension) + len(native) + len(bridge),
        "syntax_ok": not parse_failures,
        "extension_imports_ok": not import_failures,
        "parse_failures": parse_failures,
        "import_failures": import_failures,
        "extension_names": [p.stem for p in extension],
        "native_names": [p.stem for p in native],
        "bridge_names": [p.stem for p in bridge],
    }


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "status": "MAIS ativo",
        "runtime": "MAIS_CANONICAL_V6",
        "identity": {
            "MAIS_not_MILK": True,
            "interoperability": "CDP_ADVISORY",
            "production_authority": False,
            "training_authority": False,
        },
        "timestamp": _utc_now(),
    }


@app.get("/api/v1/mais/health")
def health() -> dict[str, Any]:
    inventory = _module_inventory()
    safe_review = SovereignDifferenceGuard().audit({}, {})
    expansion = _context_expansion()
    return {
        "status": "READY" if inventory["syntax_ok"] and inventory["extension_imports_ok"] else "DEGRADED",
        "identity": "MAIS",
        "separate_from_milk": True,
        "inventory": inventory,
        "functional_proofs": {
            "difference_guard": safe_review["decision"] == "ALLOW_ADVISORY",
            "domain_contracts": len(DOMAINS) == 7,
            "cip_routes": len(OPERATIONS) == 7,
            "hypermultiaxial_axes": len(AXES) == 15,
        },
        "authority": {
            "production": False,
            "training": False,
            "publication": False,
            "graph_mutation": False,
        },
        "context_expansion": expansion,
        "timestamp": _utc_now(),
    }


@app.get("/api/v1/mais/architecture")
def architecture() -> dict[str, Any]:
    return {
        "schema": "mais.runtime.architecture.v6",
        "inventory": _module_inventory(),
        "domains": list(DOMAINS),
        "cip_operations": sorted(OPERATIONS),
        "hypermultiaxial_axes": list(AXES),
        "difference_invariants": list(invariant_registry()),
        "normative_sources": source_registry(),
        "milk_dependency": "INTEROPERABILITY_ONLY",
        "cdp_dependency": "SEPARATE_ADVISORY_PROTOCOL",
        "context_expansion": _context_expansion(),
    }


@app.post("/api/v1/mais/review")
def review(request: ReviewRequest) -> dict[str, Any]:
    return {
        "status": "MAIS_ADVISORY_REVIEW",
        "result": evaluate_evidence(request.event),
        "execution": False,
        "publication": False,
    }


@app.post("/api/v1/mais/domain/inspect")
def domain_inspect(request: DomainRequest) -> dict[str, Any]:
    try:
        result = inspect_domain(request.domain, request.record)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"status": "DOMAIN_REVIEW", "result": result}


@app.post("/api/v1/mais/difference/audit")
def difference_audit(request: DifferenceRequest) -> dict[str, Any]:
    return SovereignDifferenceGuard().audit(request.proposal, request.context)


@app.post("/api/v1/mais/cip/route")
def cip_route(request: RouteRequest) -> dict[str, Any]:
    if request.operation not in OPERATIONS:
        raise HTTPException(status_code=422, detail="Unsupported CIP operation")
    return {
        "operation": request.operation,
        "agents": route(request.operation),
        "executed": False,
        "production_authority": False,
    }
