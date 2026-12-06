"""Canonical private entry point for the qualified MILK evidence index."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

STAGING = Path(r"G:\MILK_SANDBOX\MILK_DEPLOY_STAGING_VERIFICADO_20261107")
LAB = STAGING / "LAB_AUTOMACOES_SOBERANAS_20261121"
BRIDGE = LAB / "MAXIMIZACAO_TRANSVERSAL_20261126" / "FEDERATED_EVIDENCE_BRIDGE_V1"
LOCATOR = LAB / "OBSERVATORY_LOCATOR_V1_20261126"
PINNED_FILES = {
    "DEPENDENCY_LOCK.json": "923e7bd099fd796541fb4cd6c3a4d12cb801441b3bc1e3569a9e2414afca3662",
    "MANAGED_ENTRYPOINT.json": "0c45d2444d412e8b248250cde2a0c5d589decfa16549b2f62bf15e704e73fb17",
}


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _assert_dependencies() -> None:
    for name, expected in PINNED_FILES.items():
        if _sha256(BRIDGE / name) != expected:
            raise ValueError("Private evidence configuration changed.")
    contract = json.loads((BRIDGE / "DEPENDENCY_LOCK.json").read_text(encoding="utf-8"))
    for path, expected in contract["sha256"].items():
        if _sha256(Path(path)) != expected:
            raise ValueError("Private evidence dependency changed.")


def bridge_qualified() -> bool:
    """Check the local locked dependency set without reading evidence content."""
    try:
        _assert_dependencies()
    except (OSError, ValueError, TypeError, KeyError):
        return False
    return True


def lookup(claim_id: str, *, human_approved: bool, limit: int = 32) -> dict:
    """Return bounded local pointers through the existing advisory evidence adapter."""
    if human_approved is not True:
        return {"decision": "BLOCK", "reason": "HUMAN_APPROVAL_REQUIRED"}
    if not re.fullmatch(r"[0-9a-fA-F]{64}", claim_id) or not 1 <= limit <= 128:
        return {"decision": "BLOCK", "reason": "INVALID_EXACT_LOOKUP"}
    try:
        _assert_dependencies()
        child_code = (
            "import json,sys;"
            "sys.path[:0]=sys.argv[1:];"
            "from milk_shadow_entrypoint import invoke;"
            "print(json.dumps(invoke(json.load(sys.stdin),human_approved=True)))"
        )
        run = subprocess.run(
            [sys.executable, "-I", "-B", "-c", child_code, str(BRIDGE),
             str(STAGING / "src"), str(LOCATOR)],
            input=json.dumps({"claim_id": claim_id, "limit": limit, "domain": "MILK"}),
            text=True, encoding="utf-8", capture_output=True, timeout=30, check=True,
        )
        result = json.loads(run.stdout)
        if result.get("decision") == "BLOCK":
            return {"decision": "BLOCK", "reason": "PRIVATE_ADAPTER_REQUIRES_REQUALIFICATION"}
        if (
            result.get("decision") != "ADVISORY_EVIDENCE_READY"
            or result.get("production_authority") is not False
            or result.get("canonical_writes") != 0
            or result.get("native", {}).get("raw_text_exported") is not False
        ):
            raise ValueError("Private evidence receipt violates the boundary.")
        return result
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        return {"decision": "BLOCK", "reason": "PRIVATE_ADAPTER_REQUIRES_REQUALIFICATION"}
