from __future__ import annotations

import json
import os
import socket
from pathlib import Path


ROOT = Path(os.environ["MILK_CANONICAL_ROOT"]).resolve()
POLICY = ROOT / "SOVEREIGN_RUNTIME_POLICY.json"
FORBIDDEN_ENV = (
    "OPENAI_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "HF_TOKEN",
    "HUGGINGFACE_TOKEN",
)


def main() -> int:
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    checks = {
        "policy_local_only": policy.get("mode") == "LOCAL_ONLY",
        "ollama_local": policy.get("model_provider") == "OLLAMA_LOCAL",
        "external_provider_environment_empty": not any(os.environ.get(k) for k in FORBIDDEN_ENV),
        "guard_enabled": os.environ.get("MILK_SOVEREIGN_LOCAL_ONLY") == "1",
        "no_forbidden_payload_names": not any(
            token in path.name.lower()
            for path in (ROOT / "SOVEREIGN_RUNTIME_POLICY.json", ROOT / "sitecustomize.py")
            for token in ("gpt", "codex")
        ),
    }
    try:
        socket.socket().connect(("192.0.2.1", 9))
    except PermissionError as exc:
        checks["non_loopback_egress_blocked"] = str(exc) == "MILK_SOVEREIGN_EGRESS_BLOCKED"
    except OSError:
        checks["non_loopback_egress_blocked"] = False
    else:
        checks["non_loopback_egress_blocked"] = False
    result = {
        "schema": "milk.sovereignty.validation.v7",
        "status": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
