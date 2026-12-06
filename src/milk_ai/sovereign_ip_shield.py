from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Finding:
    severity: str
    kind: str
    path: str
    preview: str


SECRET_PATTERNS = [
    ("PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.I)),
    ("AUTHORIZATION", re.compile(r"\bAuthorization\s*:\s*(?:Bearer|Basic)\s+\S+", re.I)),
    ("BEARER_TOKEN", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}", re.I)),
    ("SECRET_ASSIGNMENT", re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd|pwd|client[_-]?secret|access[_-]?key)\b"
        r"\s*[:=]\s*[\"']?[^\s,\"'}]{6,}"
    )),
]

IP_PATTERNS = [
    ("ENV_FILE", re.compile(r"(?i)(?:^|[\\/])\.env(?:$|[.\s\\/])")),
    ("INTERNAL_SOURCE_PATH", re.compile(r"(?i)(?:src[\\/]+milk_ai|_MILK_BACKUPS|MILK_AI_STATE_CANONICO)")),
    ("LOCAL_USER_PATH", re.compile(r"(?i)\b[A-Z]:\\Users\\[^\\\s]+\\", re.I)),
    ("MODEL_ARTIFACT", re.compile(r"(?i)(?:models[\\/].+\.(?:npz|pkl|pt|pth|safetensors))")),
    ("INTERNAL_HASH", re.compile(r"\b[a-f0-9]{64}\b", re.I)),
]

PUBLIC_ACTIONS = {
    "PUBLIC_DEPLOY",
    "NETWORK_WRITE",
    "REMOTE_SERVICE_CHANGE",
    "EXPORT_PUBLIC_ARTIFACT",
}


def _walk(value: Any, path: str = "$"):
    if isinstance(value, dict):
        # Field names are part of the payload too. Never echo them into
        # findings: a malicious key can itself contain secret material.
        for index, (k, v) in enumerate(value.items()):
            if isinstance(k, str):
                yield f"{path}.field[{index}].name", k
            yield from _walk(v, f"{path}.field[{index}].value")
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            yield from _walk(v, f"{path}[{i}]")
    elif isinstance(value, str):
        yield path, value


def inspect_payload(payload: Any) -> dict[str, Any]:
    findings: list[Finding] = []

    for path, text in _walk(payload):
        for kind, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(Finding(
                    severity="SECRET",
                    kind=kind,
                    path=path,
                    preview="<redacted>",
                ))

        for kind, pattern in IP_PATTERNS:
            if pattern.search(text):
                findings.append(Finding(
                    severity="CONFIDENTIAL",
                    kind=kind,
                    path=path,
                    preview="<redacted>",
                ))

    severity_order = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "SECRET": 3}
    max_severity = "PUBLIC"
    for f in findings:
        if severity_order[f.severity] > severity_order[max_severity]:
            max_severity = f.severity

    return {
        "schema": "milk.sovereign_ip_shield.inspect.v1",
        "classification": max_severity,
        "finding_count": len(findings),
        "findings": [
            {
                "severity": f.severity,
                "kind": f.kind,
                "path": f.path,
                "preview": f.preview,
            }
            for f in findings
        ],
        "safe_for_public_egress": len(findings) == 0,
    }


def guard_proposal_payload(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action = str(action or "").strip().upper()
    report = inspect_payload(payload)

    # Never allow secrets into privileged proposal/egress payloads.
    if report["classification"] == "SECRET":
        raise PermissionError(
            "MILK_IP_SHIELD_BLOCK: secret material detected in proposal payload."
        )

    # Public/network operations must not carry internal architecture identifiers,
    # local paths, model artefacts, hashes or environment references.
    if action in PUBLIC_ACTIONS and report["classification"] == "CONFIDENTIAL":
        raise PermissionError(
            "MILK_IP_SHIELD_BLOCK: confidential MILK material detected in public/network payload."
        )

    return payload


def public_redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: public_redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [public_redact(v) for v in value]
    if not isinstance(value, str):
        return value

    text = value
    for _, pattern in SECRET_PATTERNS + IP_PATTERNS:
        text = pattern.sub("[MILK_REDACTED]", text)
    return text

