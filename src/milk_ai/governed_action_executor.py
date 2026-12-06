from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = (
    ROOT
    / "data"
    / "governed_action_executor"
)

PROPOSAL_LEDGER = (
    DATA_DIR
    / "proposals_v1.jsonl"
)

EXECUTION_LEDGER = (
    DATA_DIR
    / "executions_v1.jsonl"
)

SANDBOX = (
    DATA_DIR
    / "sandbox"
)

# ------------------------------------------------------------
# Explicit read roots.
# No access outside these locations.
# ------------------------------------------------------------

AUTHORIZED_READ_ROOTS = (
    ROOT / "corpus",
    ROOT / "data",
    ROOT / "_MILK_LEARNING",
)

MAX_READ_BYTES = 1024 * 1024
MAX_EXPORT_CHARS = 250_000

ALLOWED_TEXT_SUFFIXES = {
    ".txt",
    ".md",
    ".json",
    ".jsonl",
    ".csv",
    ".yaml",
    ".yml",
}

ALLOWED_EXPORT_SUFFIXES = {
    ".txt",
    ".md",
    ".json",
    ".csv",
}

SENSITIVE_NAMES = {
    ".env",
    ".env.local",
    ".env.production",
    "credentials.json",
    "secrets.json",
    "secret.json",
    "id_rsa",
    "id_ed25519",
}

SENSITIVE_FRAGMENTS = (
    "credential",
    "password",
    "passwd",
    "secret",
    "private_key",
    "private-key",
    "api_key",
    "apikey",
    "access_token",
    "refresh_token",
)

SENSITIVE_SUFFIXES = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".crt",
}


def _now():
    return (
        datetime.now(timezone.utc)
        .isoformat()
    )


def _append(path, payload):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as f:

        f.write(
            json.dumps(
                payload,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            )
        )

        f.write("\n")


def _load_latest_proposal(
    proposal_id,
):

    if not PROPOSAL_LEDGER.exists():
        return None

    latest = None

    with PROPOSAL_LEDGER.open(
        "r",
        encoding="utf-8",
    ) as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            row = json.loads(line)

            if (
                row.get("proposal_id")
                ==
                proposal_id
            ):
                latest = row

    return latest


def _execution_exists(
    proposal_id,
):

    if not EXECUTION_LEDGER.exists():
        return False

    with EXECUTION_LEDGER.open(
        "r",
        encoding="utf-8",
    ) as f:

        for line in f:

            line = line.strip()

            if not line:
                continue

            row = json.loads(line)

            if (
                row.get("proposal_id")
                ==
                proposal_id
                and
                row.get("status")
                ==
                "EXECUTED"
            ):
                return True

    return False


def _is_sensitive(path: Path):

    name = path.name.lower()

    if name in SENSITIVE_NAMES:
        return True

    if path.suffix.lower() in SENSITIVE_SUFFIXES:
        return True

    if name.startswith("."):
        return True

    return any(
        fragment in name
        for fragment in SENSITIVE_FRAGMENTS
    )


def _resolve_authorized_read(
    supplied,
):

    raw = Path(
        str(supplied)
    )

    if raw.is_absolute():
        candidate = raw
    else:
        candidate = ROOT / raw

    candidate = candidate.resolve(
        strict=True
    )

    if not candidate.is_file():
        raise PermissionError(
            "AUTHORIZED_READ_REQUIRES_FILE"
        )

    allowed = False

    for root in AUTHORIZED_READ_ROOTS:

        if not root.exists():
            continue

        root_resolved = root.resolve(
            strict=True
        )

        if (
            candidate == root_resolved
            or
            root_resolved
            in candidate.parents
        ):
            allowed = True
            break

    if not allowed:
        raise PermissionError(
            "READ_PATH_OUTSIDE_AUTHORIZED_ROOTS"
        )

    # Every component is inspected, not only basename.
    for component in candidate.parts:

        component_path = Path(
            component
        )

        if _is_sensitive(
            component_path
        ):
            raise PermissionError(
                "SENSITIVE_PATH_BLOCKED"
            )

    if (
        candidate.suffix.lower()
        not in ALLOWED_TEXT_SUFFIXES
    ):
        raise PermissionError(
            "FILE_TYPE_NOT_AUTHORIZED"
        )

    size = candidate.stat().st_size

    if size > MAX_READ_BYTES:
        raise PermissionError(
            "AUTHORIZED_READ_SIZE_LIMIT_EXCEEDED"
        )

    return candidate


def _safe_export_name(
    supplied,
):

    name = Path(
        str(supplied)
    ).name

    if not name:
        raise PermissionError(
            "INVALID_EXPORT_NAME"
        )

    path = Path(name)

    if _is_sensitive(path):
        raise PermissionError(
            "SENSITIVE_EXPORT_NAME_BLOCKED"
        )

    if (
        path.suffix.lower()
        not in ALLOWED_EXPORT_SUFFIXES
    ):
        raise PermissionError(
            "EXPORT_FILE_TYPE_NOT_AUTHORIZED"
        )

    return name


class GovernedActionExecutor:

    schema = (
        "milk.governed_action_executor.v1_1"
    )

    executable_actions = {
        "WRITE_SANDBOX_CANARY",
        "READ_AUTHORIZED_TEXT",
        "EXPORT_SANDBOX_ARTIFACT",
    }

    denied_actions = {
        "DELETE_FILE",
        "MOVE_FILE",
        "WRITE_ARBITRARY_FILE",
        "RUN_COMMAND",
        "NETWORK_REQUEST",
        "SEND_EMAIL",
        "PUBLISH_WEB",
        "MUTATE_GRAPH",
        "TRAIN_MODEL",
        "MODIFY_CORE",
        "MODIFY_SELECTION",
        "NEXTCLOUD_WRITE",
        "NEXTCLOUD_READ",
    }


    def propose(
        self,
        action_type,
        payload=None,
        *,
        reason=None,
    ):

        action_type = str(
            action_type
        ).strip().upper()

        payload = (
            dict(payload)
            if isinstance(
                payload,
                dict,
            )
            else {}
        )

        if (
            action_type
            not in self.executable_actions
        ):
            policy_allowed = False
        else:
            policy_allowed = True

        proposal_id = secrets.token_hex(
            12
        )

        approval_code = (
            secrets.token_hex(4)
            .upper()
        )

        action_material = json.dumps(
            {
                "action_type":
                    action_type,

                "payload":
                    payload,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )

        action_sha256 = hashlib.sha256(
            action_material.encode(
                "utf-8"
            )
        ).hexdigest()

        approval_sha256 = hashlib.sha256(
            approval_code.encode(
                "utf-8"
            )
        ).hexdigest()

        proposal = {
            "schema":
                "milk.action_proposal.v1_1",

            "proposal_id":
                proposal_id,

            "timestamp_utc":
                _now(),

            "action_type":
                action_type,

            "action_sha256":
                action_sha256,

            "payload":
                payload,

            "reason":
                reason,

            "human_approval_required":
                True,

            "execution_allowed_by_policy":
                policy_allowed,

            "status":
                "PENDING_HUMAN_APPROVAL",

            "approval_code_sha256":
                approval_sha256,

            "approval_code_plaintext_stored":
                False,

            "external_action_executed":
                False,

            "network_allowed":
                False,

            "core_mutation_allowed":
                False,

            "graph_mutation_allowed":
                False,

            "training_allowed":
                False,
        }

        _append(
            PROPOSAL_LEDGER,
            proposal,
        )

        return {
            "proposal":
                proposal,

            "human_approval_code":
                approval_code,
        }


    def _verify(
        self,
        proposal_id,
        approval_code,
    ):

        proposal = _load_latest_proposal(
            proposal_id
        )

        if proposal is None:
            raise RuntimeError(
                "UNKNOWN_PROPOSAL"
            )

        if _execution_exists(
            proposal_id
        ):
            raise RuntimeError(
                "PROPOSAL_ALREADY_EXECUTED"
            )

        expected = proposal.get(
            "approval_code_sha256"
        )

        supplied = hashlib.sha256(
            str(
                approval_code
            ).strip().upper().encode(
                "utf-8"
            )
        ).hexdigest()

        if supplied != expected:
            raise PermissionError(
                "HUMAN_APPROVAL_CODE_INVALID"
            )

        if (
            proposal.get(
                "human_approval_required"
            )
            is not True
        ):
            raise PermissionError(
                "INVALID_APPROVAL_POLICY"
            )

        action_type = proposal.get(
            "action_type"
        )

        if (
            action_type
            not in self.executable_actions
        ):
            raise PermissionError(
                "ACTION_NOT_AUTHORIZED_BY_POLICY"
            )

        return proposal


    def approve_and_execute(
        self,
        proposal_id,
        approval_code,
    ):

        proposal = self._verify(
            proposal_id,
            approval_code,
        )

        action_type = proposal[
            "action_type"
        ]

        payload = (
            proposal.get(
                "payload"
            )
            or {}
        )

        # ====================================================
        # 1. SANDBOX CANARY
        # ====================================================

        if (
            action_type
            ==
            "WRITE_SANDBOX_CANARY"
        ):

            SANDBOX.mkdir(
                parents=True,
                exist_ok=True,
            )

            target = (
                SANDBOX
                /
                (
                    "canary_"
                    + proposal_id
                    + ".txt"
                )
            )

            sandbox = SANDBOX.resolve()
            target_resolved = target.resolve()

            if (
                sandbox
                not in target_resolved.parents
            ):
                raise PermissionError(
                    "SANDBOX_ESCAPE_BLOCKED"
                )

            if target.exists():
                raise RuntimeError(
                    "TARGET_ALREADY_EXISTS"
                )

            target.write_text(
                (
                    "MILK_GOVERNED_ACTION_EXECUTOR_V1_CANARY\n"
                    "proposal_id="
                    + proposal_id
                    + "\n"
                ),
                encoding="utf-8",
                newline="\n",
            )

            artifact_hash = hashlib.sha256(
                target.read_bytes()
            ).hexdigest()

            result = {
                "target_relative_path":
                    str(
                        target.relative_to(
                            ROOT
                        )
                    ),

                "artifact_sha256":
                    artifact_hash,
            }

        # ====================================================
        # 2. AUTHORIZED LOCAL TEXT READ
        # ====================================================

        elif (
            action_type
            ==
            "READ_AUTHORIZED_TEXT"
        ):

            source = _resolve_authorized_read(
                payload.get(
                    "path",
                    ""
                )
            )

            raw = source.read_bytes()

            text = raw.decode(
                "utf-8",
                errors="replace",
            )

            result = {
                "source_relative_path":
                    str(
                        source.relative_to(
                            ROOT
                        )
                    ),

                "source_sha256":
                    hashlib.sha256(
                        raw
                    ).hexdigest(),

                "bytes_read":
                    len(raw),

                "content":
                    text,
            }

        # ====================================================
        # 3. GOVERNED SANDBOX EXPORT
        # ====================================================

        elif (
            action_type
            ==
            "EXPORT_SANDBOX_ARTIFACT"
        ):

            name = _safe_export_name(
                payload.get(
                    "name",
                    ""
                )
            )

            content = str(
                payload.get(
                    "content",
                    ""
                )
            )

            if (
                len(content)
                >
                MAX_EXPORT_CHARS
            ):
                raise PermissionError(
                    "EXPORT_CONTENT_LIMIT_EXCEEDED"
                )

            SANDBOX.mkdir(
                parents=True,
                exist_ok=True,
            )

            target = (
                SANDBOX
                /
                (
                    proposal_id
                    + "_"
                    + name
                )
            )

            sandbox = SANDBOX.resolve()
            target_resolved = target.resolve()

            if (
                sandbox
                not in target_resolved.parents
            ):
                raise PermissionError(
                    "SANDBOX_ESCAPE_BLOCKED"
                )

            if target.exists():
                raise RuntimeError(
                    "TARGET_ALREADY_EXISTS"
                )

            target.write_text(
                content,
                encoding="utf-8",
                newline="\n",
            )

            result = {
                "target_relative_path":
                    str(
                        target.relative_to(
                            ROOT
                        )
                    ),

                "artifact_sha256":
                    hashlib.sha256(
                        target.read_bytes()
                    ).hexdigest(),

                "bytes_written":
                    target.stat().st_size,
            }

        else:

            raise PermissionError(
                "NO_EXECUTION_ADAPTER"
            )

        execution = {
            "schema":
                "milk.action_execution.v1_1",

            "proposal_id":
                proposal_id,

            "timestamp_utc":
                _now(),

            "action_type":
                action_type,

            "status":
                "EXECUTED",

            "human_approval_verified":
                True,

            "network_used":
                False,

            "core_mutated":
                False,

            "graph_mutated":
                False,

            "training_performed":
                False,

            **result,
        }

        # Avoid duplicating returned read contents
        # into the persistent execution ledger.
        ledger_record = {
            key: value
            for key, value
            in execution.items()
            if key != "content"
        }

        _append(
            EXECUTION_LEDGER,
            ledger_record,
        )

        return execution


_EXECUTOR = None


def get_executor():

    global _EXECUTOR

    if _EXECUTOR is None:
        _EXECUTOR = (
            GovernedActionExecutor()
        )

    return _EXECUTOR


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_governed_action_executor_v1"
    )

    # Existing V1 bridge methods remain valid.
    # Replace them deterministically so fresh imports
    # and upgraded runtimes use V1.1 executor behavior.

    def propose_action(
        self,
        action_type,
        payload=None,
        *,
        reason=None,
    ):

        result = (
            get_executor().propose(
                action_type,
                payload,
                reason=reason,
            )
        )

        self.last_action_proposal = (
            result["proposal"]
        )

        return result


    def approve_and_execute_action(
        self,
        proposal_id,
        approval_code,
    ):

        result = (
            get_executor()
            .approve_and_execute(
                proposal_id,
                approval_code,
            )
        )

        self.last_action_execution = (
            result
        )

        return result


    RuntimeResearchBridge.propose_action = (
        propose_action
    )

    RuntimeResearchBridge.approve_and_execute_action = (
        approve_and_execute_action
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )

# MILK SECURITY BOUNDARY FABRIC V1
from milk_ai.security_boundary_fabric_v1 import require_proposal_allowed as _milk_sec_prop_v1, bind_payload as _milk_bind_v1, require_execution_context as _milk_exec_ctx_v1
_milk_cls_v1 = GovernedActionExecutor
_milk_orig_prop_v1 = _milk_cls_v1.propose
_milk_orig_exec_v1 = _milk_cls_v1.approve_and_execute
def _milk_prop_v1(self, action_type, payload=None, *, reason=None):
    _sec=_milk_sec_prop_v1(action_type,payload)
    return _milk_orig_prop_v1(self,action_type,_milk_bind_v1(payload,_sec),reason=reason)
def _milk_exec_v1(self, proposal_id, approval_code):
    _proposal=self._verify(proposal_id,approval_code)
    _milk_exec_ctx_v1(_proposal)
    _milk_sec_prop_v1(_proposal['action_type'], _proposal.get('payload') or {})
    return _milk_orig_exec_v1(self,proposal_id,approval_code)
_milk_cls_v1.propose=_milk_prop_v1
_milk_cls_v1.approve_and_execute=_milk_exec_v1
_milk_security_boundary_fabric_v1_installed=True

# === MAIS PRIMACY SHADOW BRIDGE V18 ===
def mais_primacy_shadow_review_v18(event):
    """Optional MAIS shadow review. Default runtime behavior is unchanged."""
    from milk_ai.mais_runtime_activation_contract_v16 import enabled as _mais_enabled
    if not _mais_enabled():
        return {
            "decision": "BYPASS_DISABLED",
            "shadow_enabled": False,
            "production_authority": False
        }
    from milk_ai.mais_runtime_shadow_service_v16 import review as _mais_review
    return _mais_review(event)
# === END MAIS PRIMACY SHADOW BRIDGE V18 ===
