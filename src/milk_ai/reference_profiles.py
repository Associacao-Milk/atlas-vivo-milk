"""MILK Reference Profiles Bridge.

Camada aditiva.
Nao redefine a arquitetura canonica.
Nao declara certificacao automaticamente.
Perfis ambiguos nunca sao aplicados automaticamente.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "REFERENCE_PROFILES.json"
AUTHORITY = ROOT / "config" / "AUTHORITY_CANONICAL.json"
KNOWLEDGE = ROOT / "config" / "MILK_KNOWLEDGE_EVOLUTION.json"


def _read(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def reference_registry() -> dict[str, Any]:
    return _read(CONFIG)


def authority_manifest() -> dict[str, Any]:
    return _read(AUTHORITY)


def knowledge_contract() -> dict[str, Any]:
    return _read(KNOWLEDGE)


def active_profiles() -> dict[str, dict[str, Any]]:
    data = reference_registry()
    return {
        p["id"]: p
        for p in data.get("profiles", [])
        if p.get("status") == "verified_reference"
    }


def unresolved_profiles() -> list[dict[str, Any]]:
    data = reference_registry()
    return [
        p for p in data.get("profiles", [])
        if p.get("status") != "verified_reference"
    ]


def projection_contract(profile_id: str) -> dict[str, Any]:
    profiles = {
        p["id"]: p for p in reference_registry().get("profiles", [])
    }

    p = profiles.get(profile_id)

    if p is None:
        return {
            "allowed": False,
            "reason": "profile_unknown"
        }

    if p.get("status") != "verified_reference":
        return {
            "allowed": False,
            "reason": "profile_not_verified",
            "profile": p
        }

    return {
        "allowed": True,
        "canonical_preserved": p.get("canonical_preserved", True),
        "profile": p
    }


def registry_snapshot() -> dict[str, Any]:
    active = active_profiles()
    unresolved = unresolved_profiles()

    return {
        "schema": "milk.reference.runtime.v1",
        "active_count": len(active),
        "active_profiles": sorted(active.keys()),
        "unresolved": [
            p.get("id") for p in unresolved
        ],
        "canonical_invariant": (
            "External standards are projections, validators, methods "
            "or adapters; never replacements for MILK canonical knowledge."
        )
    }