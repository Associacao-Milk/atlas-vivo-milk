from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from milk_ai.sovereign_ip_shield import guard_proposal_payload as _milk_guard_proposal_payload


@dataclass(frozen=True)
class AutonomyPolicy:
    safe_prepare: tuple[str, ...] = (
        "ASSESS_CAPABILITIES",
        "BUILD_DOMAIN_LAUNCH_PLAN",
        "STAGE_DOMAIN_LAUNCH",
        "BUILD_RESEARCH_RADAR_PLAN",
        "BUILD_CAPABILITY_COMPOSITION_PLAN",
    )
    requires_final_approval: tuple[str, ...] = (
        "PUBLIC_DEPLOY",
        "NETWORK_WRITE",
        "REMOTE_SERVICE_CHANGE",
        "TRAINING_PROMOTION",
        "CORE_MUTATION",
        "GRAPH_MUTATION",
        "SENSITIVE_WRITE",
    )
    denied_until_separately_proven: tuple[str, ...] = (
        "ARBITRARY_SHELL",
        "DELETE_OUTSIDE_SANDBOX",
        "SECRET_EXPORT",
        "UNBOUNDED_NETWORK",
        "AUTONOMOUS_CORE_TRAINING",
    )


class GovernedAutonomyController:
    """
    MILK governed autonomy:
      observe -> compose -> plan -> stage -> prove -> ask approval -> execute
    This controller never executes privileged actions unless an explicit approval
    record exists for the exact immutable proposal hash.
    """

    SCHEMA = "milk.governed_autonomy.v1"

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.data = self.root / "data" / "governed_autonomy"
        self.data.mkdir(parents=True, exist_ok=True)
        self.proposals = self.data / "proposals_v1.jsonl"
        self.approvals = self.data / "approvals_v1.jsonl"
        self.executions = self.data / "executions_v1.jsonl"
        self.stage = self.data / "stage"
        self.stage.mkdir(parents=True, exist_ok=True)
        self.policy = AutonomyPolicy()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _canonical_json(obj: dict[str, Any]) -> str:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    @classmethod
    def _hash(cls, obj: dict[str, Any]) -> str:
        return hashlib.sha256(cls._canonical_json(obj).encode("utf-8")).hexdigest()

    @staticmethod
    def _append(path: Path, obj: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    @staticmethod
    def _read_jsonl(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        out = []
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def inventory(self) -> dict[str, Any]:
        expected = {
            "persistent_memory": self.root / "src" / "milk_ai" / "persistent_cognitive_memory.py",
            "provenance": self.root / "src" / "milk_ai" / "relational_provenance_evidence_fabric.py",
            "epistemic_risk": self.root / "src" / "milk_ai" / "epistemic_risk_fabric.py",
            "specialist_council": self.root / "src" / "milk_ai" / "specialist_neural_council.py",
            "meta_router": self.root / "src" / "milk_ai" / "pareto_meta_router_shadow.py",
            "ranking_bus": self.root / "src" / "milk_ai" / "runtime_ranking_bus.py",
            "cognitive_trace": self.root / "src" / "milk_ai" / "cognitive_trace.py",
            "experience_capture": self.root / "src" / "milk_ai" / "cognitive_experience_capture.py",
            "action_executor": self.root / "src" / "milk_ai" / "governed_action_executor.py",
            "continual_learning": self.root / "src" / "milk_ai" / "governed_continual_learning.py",
            "new_method_domain_specialist": self.root / "src" / "milk_ai" / "new_method_domain_specialist_shadow.py",
            "new_method_council_adapter": self.root / "src" / "milk_ai" / "new_method_council_adapter_v1.py",
            "new_method_router": self.root / "src" / "milk_ai" / "new_method_meta_router_shadow_v1.py",
            "new_method_authority": self.root / "src" / "milk_ai" / "new_method_band_authority_v1.py",
        }
        return {
            "schema": self.SCHEMA,
            "timestamp_utc": self._now(),
            "root": str(self.root),
            "capabilities": {k: p.exists() for k, p in expected.items()},
            "composition_before_expansion": True,
            "automatic_training": False,
            "automatic_privileged_execution": False,
        }

    def build_domain_launch_plan(self, domain: str = "ia.associacaomilk.pt") -> dict[str, Any]:
        inv = self.inventory()
        return {
            "schema": self.SCHEMA,
            "kind": "DOMAIN_LAUNCH_PLAN",
            "timestamp_utc": self._now(),
            "domain": domain,
            "principles": [
                "MILK identity preserved",
                "composition before expansion",
                "real runtime behind a minimal governed gateway",
                "experience capture without automatic training",
                "cognitive trace without public disclosure of internals",
                "deny-by-default external actions",
                "human final approval before public deployment",
            ],
            "existing_capabilities": inv["capabilities"],
            "phases": [
                {
                    "name": "LOCAL_PREPARE",
                    "privileged": False,
                    "actions": [
                        "verify runtime health",
                        "prepare minimal same-origin gateway contract",
                        "prepare sanitized telemetry contract",
                        "prepare experience-capture contract",
                        "prepare rollback manifest",
                    ],
                },
                {
                    "name": "PRIVATE_CANARY",
                    "privileged": False,
                    "actions": [
                        "run one local end-to-end canary",
                        "confirm no core mutation",
                        "confirm experience capture is advisory only",
                    ],
                },
                {
                    "name": "PUBLIC_COMMIT",
                    "privileged": True,
                    "requires_final_approval": True,
                    "actions": [
                        "enable approved network path",
                        "publish gateway",
                        "enable HTTPS",
                        "bind ia.associacaomilk.pt",
                    ],
                },
            ],
            "public_commit_allowed_now": False,
            "reason": "PUBLIC_DEPLOY requires an exact, separately approved execution proposal.",
        }

    def propose(self, action: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        action = action.strip().upper()
        payload = _milk_guard_proposal_payload(action, payload)

        if action in self.policy.denied_until_separately_proven:
            raise PermissionError(f"Action denied until separately proven: {action}")

        privileged = action in self.policy.requires_final_approval
        if action not in self.policy.safe_prepare and not privileged:
            raise PermissionError(f"Action is not allowlisted: {action}")

        body = {
            "schema": self.SCHEMA,
            "proposal_id": secrets.token_hex(12),
            "timestamp_utc": self._now(),
            "action": action,
            "payload": payload,
            "privileged": privileged,
            "requires_final_approval": privileged,
            "status": "PROPOSED",
        }
        body["proposal_sha256"] = self._hash(body)
        if privileged:
            body["approval_code"] = secrets.token_hex(4).upper()

        self._append(self.proposals, body)
        return body

    def approve(self, proposal_id: str, approval_code: str) -> dict[str, Any]:
        props = [p for p in self._read_jsonl(self.proposals) if p.get("proposal_id") == proposal_id]
        if not props:
            raise KeyError("Unknown proposal_id")
        proposal = props[-1]
        if proposal.get("requires_final_approval") is not True:
            raise PermissionError("This proposal does not require privileged approval.")
        if approval_code.strip().upper() != proposal.get("approval_code"):
            raise PermissionError("Approval code mismatch.")

        approval = {
            "schema": self.SCHEMA,
            "proposal_id": proposal_id,
            "proposal_sha256": proposal["proposal_sha256"],
            "timestamp_utc": self._now(),
            "approved": True,
            "status": "APPROVED",
        }
        self._append(self.approvals, approval)
        return approval

    def stage_domain_launch(self, domain: str = "ia.associacaomilk.pt") -> dict[str, Any]:
        plan = self.build_domain_launch_plan(domain)
        manifest = {
            "schema": self.SCHEMA,
            "timestamp_utc": self._now(),
            "domain": domain,
            "mode": "STAGED_ONLY",
            "runtime_identity_preserved": True,
            "experience_capture": {
                "enabled_by_design": True,
                "automatic_training": False,
                "sanitized_capture_only": True,
            },
            "public_network_change": False,
            "requires_final_approval_for_public_commit": True,
            "plan": plan,
        }
        path = self.stage / "domain_launch_manifest_v1.json"
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"manifest": str(path), **manifest}

    def status(self) -> dict[str, Any]:
        return {
            "schema": self.SCHEMA,
            "timestamp_utc": self._now(),
            "inventory": self.inventory(),
            "proposal_count": len(self._read_jsonl(self.proposals)),
            "approval_count": len(self._read_jsonl(self.approvals)),
            "execution_count": len(self._read_jsonl(self.executions)),
            "policy": {
                "safe_prepare": self.policy.safe_prepare,
                "requires_final_approval": self.policy.requires_final_approval,
                "denied_until_separately_proven": self.policy.denied_until_separately_proven,
            },
        }



# MILK AUTONOMY SECURITY BOUNDARY V1
from milk_ai.security_boundary_fabric_v1 import require_proposal_allowed as _milk_aut_prop_guard_v1, bind_payload as _milk_aut_bind_v1, require_execution_context as _milk_aut_exec_ctx_v1
_milk_aut_cls_v1 = GovernedAutonomyController
_milk_aut_orig_prop_v1 = _milk_aut_cls_v1.propose
_milk_aut_orig_approve_v1 = _milk_aut_cls_v1.approve
def _milk_aut_prop_v1(self, action, payload):
    _sec=_milk_aut_prop_guard_v1(action,payload)
    return _milk_aut_orig_prop_v1(self,action,_milk_aut_bind_v1(payload,_sec))
def _milk_aut_approve_v1(self, proposal_id, approval_code):
    _rows=self._read_jsonl()
    _proposal=next((p for p in reversed(_rows) if p.get("proposal_id")==proposal_id),None)
    if _proposal is None:
        raise KeyError(proposal_id)
    _milk_aut_exec_ctx_v1(_proposal)
    return _milk_aut_orig_approve_v1(self,proposal_id,approval_code)
_milk_aut_cls_v1.propose=_milk_aut_prop_v1
_milk_aut_cls_v1.approve=_milk_aut_approve_v1
_milk_autonomy_security_boundary_v1_installed=True
