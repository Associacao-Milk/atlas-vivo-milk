#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

POLICY_ID = "MILK-TITLE-HYGIENE-V1"
FORBIDDEN = [
    r"\bLOTE\s*\d*\b",
    r"\bRELAT[ÓO]RIO\b",
    r"\bDIAGN[ÓO]STICO\b",
    r"\bRECUPERA[CÇ][AÃ]O\b",
    r"\bAUDITORIA\b",
    r"\bCHECKPOINT\b",
    r"\bHANDOFF\b",
    r"\bESTADO\s+CAN[ÓO]NICO\b",
    r"\bEXECU[CÇ][AÃ]O\s+T[ÉE]CNICA\b",
]
VISIBLE_TITLE_KEYS = {
    "title", "titulo", "título", "canonical_title", "public_title",
    "presentation_title", "display_title", "heading", "section_title",
    "chapter_title", "document_title", "export_title"
}
INTERNAL_METADATA_KEYS = {
    "source_title", "source_locator", "source_revision", "decision_log",
    "derived_from", "internal_provenance", "historical_label"
}


def has_forbidden_marker(value: str) -> bool:
    return any(re.search(pattern, value, flags=re.I) for pattern in FORBIDDEN)


def walk(node: Any, path: str = "$", violations: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    violations = violations if violations is not None else []
    if isinstance(node, dict):
        for key, value in node.items():
            current = f"{path}.{key}"
            key_norm = str(key).strip().lower()
            if key_norm in INTERNAL_METADATA_KEYS:
                continue
            if key_norm in VISIBLE_TITLE_KEYS and isinstance(value, str) and has_forbidden_marker(value):
                violations.append({"path": current, "value": value})
            walk(value, current, violations)
    elif isinstance(node, list):
        for idx, value in enumerate(node):
            walk(value, f"{path}[{idx}]", violations)
    return violations


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: title_hygiene_guard.py <json-file>")
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding="utf-8"))
    violations = walk(data)
    receipt = {
        "policy_id": POLICY_ID,
        "file": str(path),
        "violations": violations,
        "passed": not violations,
        "blocking": False,
        "action": "preserve operational marker only in internal provenance; continue processing; never invent a visible replacement title",
        "rule": "Operational labels may survive only in internal provenance metadata, never in visible research titles."
    }
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
