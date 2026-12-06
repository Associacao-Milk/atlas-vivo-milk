"""MILK IA — NGSI-LD / CNMD export (projection-only, never mutates internal model).

Converts MILK internal Source/Chunk/Answer dataclasses into NGSI-LD entity
documents and CNMD-style data records. The internal model is untouched: this
module only reads dicts and produces new dicts in the target formats.
"""
from __future__ import annotations

import json
from typing import Any

from .ontology import MILK_NS, ONTOLOGY_VERSION

NGSI_LD_TYPES = {
    "Source": "milk:Source",
    "Chunk": "milk:Chunk",
    "Answer": "milk:Answer",
    "Annotation": "oa:Annotation",
}


def to_ngsi_ld(entity_type: str, entity_id: str, properties: dict[str, Any]) -> dict[str, Any]:
    """Build a single NGSI-LD entity document from MILK properties.

    Scalar values and free-text lists become NGSI-LD Properties. A list is
    projected as Relationships only when every item is an explicit resource
    IRI; the exporter never invents a target entity from arbitrary text.
    """
    if not isinstance(entity_type, str) or not entity_type.strip():
        raise ValueError("entity_type required")
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("entity_id required")
    if not isinstance(properties, dict):
        raise ValueError("properties must be a dict")
    if {"id", "type", "@context"}.intersection(properties):
        raise ValueError("properties cannot replace NGSI-LD identity or context")
    ngsi_type = NGSI_LD_TYPES.get(entity_type, f"milk:{entity_type}")
    entity: dict[str, Any] = {
        "id": f"urn:milk:{entity_type}:{entity_id}",
        "type": ngsi_type,
        "@context": [
            "https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
            {"milk": MILK_NS},
        ],
    }
    for key, value in properties.items():
        if value is None:
            continue
        if isinstance(value, list) and value and all(
            isinstance(v, str) and (v.startswith("urn:") or v.startswith("https://") or v.startswith("http://"))
            for v in value
        ):
            # Explicit resource references only; never turn text into Chunk IDs.
            entity[key] = [
                {"type": "Relationship", "object": v}
                for v in value
            ]
        elif isinstance(value, (dict,)):
            entity[key] = {"type": "Property", "value": value}
        else:
            entity[key] = {"type": "Property", "value": value}
    return entity


def to_cnmd_record(entity_type: str, entity_id: str, properties: dict[str, Any]) -> dict[str, Any]:
    """Build a CNMD-style flat projection (Catálogo Nacional de Modelos de Dados).

    This is not a claim of registration or validation by the catalogue.
    """
    if not isinstance(entity_type, str) or not entity_type.strip():
        raise ValueError("entity_type required")
    if not isinstance(entity_id, str) or not entity_id.strip():
        raise ValueError("entity_id required")
    if not isinstance(properties, dict):
        raise ValueError("properties must be a dict")
    if {"id", "tipo", "schema_version", "origem"}.intersection(properties):
        raise ValueError("properties cannot replace CNMD projection identity")
    record: dict[str, Any] = {
        "id": entity_id,
        "tipo": entity_type,
        "schema_version": ONTOLOGY_VERSION,
        "origem": "MILK_IA",
    }
    record.update({k: v for k, v in properties.items() if v is not None})
    return record


def export_source_ngsi(source_meta: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(source_meta, dict) or not isinstance(source_meta.get("source_id"), str) or not source_meta["source_id"].strip():
        raise ValueError("source_id required for NGSI-LD projection")
    props = {
        "sha256": source_meta.get("sha256"),
        "visibility": source_meta.get("visibility"),
        "epistemicState": source_meta.get("epistemic_state"),
        "responsibleEntity": source_meta.get("responsible_entity"),
        "municipality": source_meta.get("municipality"),
        "parish": source_meta.get("parish"),
        "documentType": source_meta.get("document_type"),
        "rgpdStatus": source_meta.get("rgpd_status"),
        "consentStatus": source_meta.get("consent_status"),
        "humanValidated": source_meta.get("human_validated"),
    }
    return to_ngsi_ld("Source", source_meta["source_id"], props)


def export_source_cnmd(source_meta: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(source_meta, dict) or not isinstance(source_meta.get("source_id"), str) or not source_meta["source_id"].strip():
        raise ValueError("source_id required for CNMD projection")
    props = {
        "sha256": source_meta.get("sha256"),
        "visibilidade": source_meta.get("visibility"),
        "estado_epistemico": source_meta.get("epistemic_state"),
        "entidade_responsavel": source_meta.get("responsible_entity"),
        "municipio": source_meta.get("municipality"),
        "freguesia": source_meta.get("parish"),
        "tipo_documento": source_meta.get("document_type"),
        "estado_rgpd": source_meta.get("rgpd_status"),
        "estado_consentimento": source_meta.get("consent_status"),
        "validado_humano": source_meta.get("human_validated"),
    }
    return to_cnmd_record("Fonte", source_meta["source_id"], props)
