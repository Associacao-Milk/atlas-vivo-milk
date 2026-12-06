"""MILK Public Experience Gate.

Carries forward the eight public engines and fail-closed consent/publication rules.
"""

from __future__ import annotations

import copy
from typing import Any

from .public_release_policy import evaluate_public_release


PUBLIC_ENGINES = {
    "PUBLIC_M01": "escuta_dialogica",
    "PUBLIC_M02": "ensaio_ludico_de_situacao",
    "PUBLIC_M03": "linguagem_viva_escuta_da_fala",
    "PUBLIC_M04": "historia_oral_orientada_por_rasto",
    "PUBLIC_M05": "salvaguarda_comunitaria_imaterial",
    "PUBLIC_M06": "participacao_museologica",
    "PUBLIC_M07": "justica_de_desenho_anti_captura",
    "PUBLIC_M08": "indexacao_leve_ontologia_forte",
}

_INTERNAL_KEYS = {
    "internal_ontology",
    "semantic_embedding",
    "private_geometry",
    "exact_geometry",
    "raw_geometry",
    "coordinates",
    "polygon",
    "multipolygon",
    "informant_location",
}


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: _sanitize(v)
            for k, v in value.items()
            if str(k).casefold() not in _INTERNAL_KEYS
        }
    if isinstance(value, list):
        return [_sanitize(v) for v in value]
    return value


def public_surface_projection(payload: dict[str, Any]) -> dict[str, Any]:
    out = _sanitize(copy.deepcopy(payload))
    out["internal_layer_exposure"] = False
    out["semantic_indexing_internal_only"] = True
    return out


def contribution_gate(
    *,
    personal_contribution: bool,
    consent: bool,
    pseudonym_option_available: bool,
    right_to_refuse_available: bool,
) -> dict[str, Any]:
    blockers = []

    if personal_contribution and not consent:
        blockers.append("consent_missing")
    if personal_contribution and not pseudonym_option_available:
        blockers.append("pseudonym_option_missing")
    if not right_to_refuse_available:
        blockers.append("right_to_refuse_missing")

    return {
        "accepted_for_review": not blockers,
        "publication_authorized": False,
        "blockers": blockers,
        "human_review_required": True,
    }


def publication_gate(
    *,
    provenance_ok: bool,
    rights_ok: bool,
    human_review: bool,
    personal_contribution: bool = False,
    consent: bool = False,
    public_payload: dict[str, Any] | None = None,
    release_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deny by default; legacy human_review cannot replace 2 approvals."""
    result = evaluate_public_release(
        payload=public_payload, manifest=release_manifest,
        provenance_ok=provenance_ok, rights_ok=rights_ok,
        personal_contribution=personal_contribution, consent=consent,
    )
    if not human_review:
        result["blockers"] = sorted(set(result["blockers"] + ["HUMAN_REVIEW_MISSING"]))
        result["can_publish"] = False
    return result
