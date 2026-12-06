from __future__ import annotations

import ctypes
import hashlib
import os
from pathlib import Path
from typing import Any


EXPECTED_CORE_SHA256 = "c3b70218b577a117aa7933e79b9823a83a12727901fdd12f9106d20f554655c2"
MANAGED_AREAS = ("AUDITORIA_MILK", "retriever_cache", "state", "data", "corpus")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _drive_free(path: Path) -> int | None:
    try:
        free = ctypes.c_ulonglong(0)
        if ctypes.windll.kernel32.GetDiskFreeSpaceExW(str(path), None, None, ctypes.byref(free)):
            return int(free.value)
    except (AttributeError, OSError):
        pass
    return None


def storage_status(root: Path) -> dict[str, Any]:
    root = root.resolve()
    core = root / "models" / "cognitive_ecology_neural_relational_max" / "neural_advisor_v1.npz"
    areas: list[dict[str, Any]] = []
    for name in MANAGED_AREAS:
        path = root / name
        if not path.exists():
            state = "MISSING"
            target = None
        else:
            if hasattr(path, "is_junction"):
                is_reparse = path.is_junction()
            else:
                info = path.lstat()
                attrs = info.st_file_attributes if hasattr(info, "st_file_attributes") else 0
                is_reparse = bool(attrs & 0x400)
            state = "EXTERNAL_VERIFIED_LINK" if is_reparse else "CANONICAL_LOCAL"
            target = str(path.resolve()) if is_reparse else None
        areas.append({"name": name, "state": state, "target": target})

    retained = sorted(str(p) for p in root.parent.glob(root.name + "/*.__MILK_LOCAL_VERIFIED_*") if p.exists())
    core_sha = _sha256(core) if core.is_file() else None
    return {
        "status": "MILK_STORAGE_INTELLIGENCE_ACTIVE",
        "architecture": "MILK_NATIVE",
        "policy": {
            "proof_before_mutation": True,
            "rollback_preserved": True,
            "training": False,
            "reindexing": False,
            "publication": False,
        },
        "core_sha256": core_sha,
        "core_valid": core_sha == EXPECTED_CORE_SHA256,
        "areas": areas,
        "verified_local_backups_retained": retained,
        "free_bytes": {"canonical_drive": _drive_free(root)},
        "decision": "REVIEW_RETAINED_BACKUPS" if retained else "STORAGE_HEALTHY",
    }
