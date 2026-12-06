"""Explicit, read-only prerequisite contract for MILK RuntimeResearchBridge."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


REQUIRED_RUNTIME_RESOURCES = (
    "biblioteca/palavra_ritual/30_RELACOES_CANONICAS.json",
    "biblioteca/motores_profundos/bootstrap_20260925",
    "biblioteca/atlas_vivo",
    "biblioteca/territorio_vivo",
    "state/territory_private/interoperability",
    "state/territory_private/relational_memory",
)


class RuntimeStatePreflightError(RuntimeError):
    """Raised before partial runtime initialization when state is incomplete."""


def preflight_runtime_state(state_dir: Path | str) -> dict[str, Any]:
    root = Path(state_dir)
    resources = []
    for relative in REQUIRED_RUNTIME_RESOURCES:
        path = root / relative
        resources.append({
            "relative_path": relative,
            "present": path.exists(),
            "kind": "file" if path.is_file() else "directory" if path.is_dir() else "missing",
        })
    missing = [item["relative_path"] for item in resources if not item["present"]]
    return {
        "schema": "milk.runtime_state_preflight.v1",
        "state_root": str(root),
        "ready": not missing,
        "missing": missing,
        "resources": resources,
        "writes": 0,
        "network": "NOT_USED",
        "meaning": "Presence contract only; no source is opened, promoted, trained, published or interpreted.",
    }


def require_runtime_state(state_dir: Path | str) -> dict[str, Any]:
    receipt = preflight_runtime_state(state_dir)
    if not receipt["ready"]:
        raise RuntimeStatePreflightError(
            "RUNTIME_STATE_PRECONDITION_FAILED: " + ", ".join(receipt["missing"])
        )
    return receipt
