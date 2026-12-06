"""MILK Living Territory Engine.

Current safe operationalization of the territorial motor:
exact geometry may be used internally, while public projections are sanitized.
"""

from __future__ import annotations

import copy
import math
from typing import Any

from .public_release_policy import evaluate_public_release


CONDITIONS = {"silencio", "tensao", "vazio_ativo", "saturacao"}
VERIFICATION_STATES = {
    "especulativa",
    "em_validacao",
    "validada",
    "aprovada_para_publicacao",
}

_PRIVATE_GEOMETRY_KEYS = {
    "latitude", "longitude", "lat", "lon", "lng",
    "coordinates", "geometry", "polygon", "multipolygon",
    "geojson", "raw_geometry", "exact_geometry",
    "private_geometry", "informant_location",
}


class LivingTerritoryError(ValueError):
    pass


def compute_relational_density(values: dict[str, Any] | None) -> float | None:
    """Preserves legacy formula as a method, never as an absolute verdict."""
    if not values:
        return None

    fields = {
        "E_c": "entidades_culturais_activas",
        "P_a": "pontuacao_actividade_ultimos_36_meses",
        "A_v": "associacoes_vivas_com_publicacao_recente",
        "D": "populacao_residente",
        "r": "raio_cobertura_efectiva_km",
    }

    n = {}
    for symbol, field in fields.items():
        if field not in values:
            raise LivingTerritoryError(f"campo obrigatório em falta: {field}")
        try:
            x = float(values[field])
        except (TypeError, ValueError) as exc:
            raise LivingTerritoryError(f"{field} deve ser numérico") from exc
        if not math.isfinite(x):
            raise LivingTerritoryError(f"{field} deve ser finito")
        n[symbol] = x

    if any(n[k] < 0 for k in ("E_c", "P_a", "A_v")):
        raise LivingTerritoryError("numerador não pode conter valores negativos")
    if n["D"] <= 0 or n["r"] <= 0:
        raise LivingTerritoryError("população e raio devem ser > 0")

    return (n["E_c"] * n["P_a"] * n["A_v"]) / (n["D"] * n["r"])


def validate_candidate_condition(condition: str | None) -> str | None:
    """Validates an explicitly supplied lens; never infers one from free text."""
    if not condition:
        return None
    value = str(condition).strip()
    if value not in CONDITIONS:
        raise LivingTerritoryError(
            "condição territorial deve ser lente conhecida ou permanecer aberta"
        )
    return value


def _strip_private_geometry(value: Any) -> Any:
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if str(key).casefold() in _PRIVATE_GEOMETRY_KEYS:
                continue
            out[key] = _strip_private_geometry(item)
        return out
    if isinstance(value, list):
        return [_strip_private_geometry(item) for item in value]
    return value


def sanitize_public_projection(record: dict[str, Any]) -> dict[str, Any]:
    """Remove exact geometry before anything can be sent to a browser."""
    public = _strip_private_geometry(copy.deepcopy(record))
    public["geometry_visibility"] = "INTERNAL_ONLY"
    public["raw_polygon_public"] = False
    public["raw_exact_geometry_public"] = False
    public["projection_mode"] = "LIVING_CULTURAL_RELATIONAL_SANITIZED"
    return public


def contains_private_geometry(value: Any) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).casefold() in _PRIVATE_GEOMETRY_KEYS:
                return True
            if contains_private_geometry(item):
                return True
    elif isinstance(value, list):
        return any(contains_private_geometry(item) for item in value)
    return False


def publication_gate(
    *,
    public_payload: dict[str, Any],
    provenance_ok: bool,
    human_review: bool,
    personal_contribution: bool = False,
    consent: bool = False,
    rights_ok: bool = True,
    release_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Public interface; requires vetted release manifest and two humans."""
    result = evaluate_public_release(
        payload=public_payload, manifest=release_manifest,
        provenance_ok=provenance_ok, rights_ok=rights_ok,
        personal_contribution=personal_contribution, consent=consent,
    )
    if not human_review:
        result["blockers"] = sorted(set(result["blockers"] + ["HUMAN_REVIEW_MISSING"]))
        result["can_publish"] = False
    if contains_private_geometry(public_payload):
        result["blockers"] = sorted(set(result["blockers"] + ["PRIVATE_GEOMETRY_EXPOSURE"]))
        result["can_publish"] = False
    return result
