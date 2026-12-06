"""Additive, deterministic epistemic ledger candidate for MILK.

No model, network, database, or external action is used here. Evidence may
support and refute a claim simultaneously. An action decision never turns a
claim into a permanent truth. Silence is a first-class expression kind.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any


SCHEMA = "milk.episteme.nonclosure.v2"
REOPEN_TRIGGERS = frozenset({
    "new_evidence", "source_correction", "community_contestation", "legal_change",
    "territorial_change", "unexpected_event", "provenance_failure", "self_critique",
})
QUALIFIED_ABSENCE_KINDS = frozenset({
    "UNKNOWN", "NOT_COLLECTED", "LOST", "WITHHELD", "NOT_APPLICABLE",
    "CONTESTED", "UNREADABLE", "NOT_YET_INTERPRETED", "DELIBERATELY_OPEN",
})


def _digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def _required(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} requires nonempty text")
    return value


@dataclass
class Claim:
    claim_id: str
    original_text: str
    source_ref: str
    expression_kind: str = "TEXT"
    supporting: list[dict[str, str]] = field(default_factory=list)
    refuting: list[dict[str, str]] = field(default_factory=list)
    action_closures: list[dict[str, str]] = field(default_factory=list)
    reopenings: list[dict[str, str]] = field(default_factory=list)
    stability_reviews: list[dict[str, str]] = field(default_factory=list)
    qualified_absences: list[dict[str, str]] = field(default_factory=list)
    event_log: list[dict[str, Any]] = field(default_factory=list)

    @property
    def epistemic_state(self) -> str:
        if self.supporting and self.refuting:
            return "BOTH"
        if self.supporting:
            if self.stability_reviews and self.stability_reviews[-1]["support_count"] == str(len(self.supporting)):
                return "PROVISIONALLY_STABLE"
            return "SUPPORTED"
        if self.refuting:
            return "REFUTED"
        return "OPEN" if self.original_text or self.expression_kind != "TEXT" else "UNKNOWN"

    @property
    def action_state(self) -> str:
        if not self.action_closures:
            return "OPEN"
        if self.reopenings and len(self.reopenings) >= len(self.action_closures):
            return "REOPENED"
        return "ACTION_CLOSED"

    def _event(self, kind: str, detail: dict[str, Any]) -> None:
        previous = self.event_log[-1]["event_hash"] if self.event_log else None
        payload = {"index": len(self.event_log), "kind": kind,
                   "detail": deepcopy(detail), "previous_hash": previous}
        self.event_log.append({**payload, "event_hash": _digest(payload)})

    def add_evidence(self, polarity: str, source_ref: str, source_sha256: str, observation: str) -> str:
        if polarity not in {"SUPPORT", "REFUTE"}:
            raise ValueError("polarity must be SUPPORT or REFUTE")
        _required(source_ref, "source_ref")
        if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in source_sha256):
            raise ValueError("source_sha256 requires 64 hexadecimal characters")
        _required(observation, "observation")
        evidence = {"source_ref": source_ref, "source_sha256": source_sha256.lower(),
                    "observation": observation}
        target = self.supporting if polarity == "SUPPORT" else self.refuting
        target.append(evidence)
        self._event("EVIDENCE_ADDED", {"polarity": polarity, **evidence})
        return self.epistemic_state

    def record_qualified_absence(self, *, kind: str, source_ref: str, reason: str,
                                 provenance_sha256: str | None = None) -> dict[str, str]:
        """Keep a distinct, attributable absence without converting it to a fact or consent."""
        if kind not in QUALIFIED_ABSENCE_KINDS:
            raise ValueError("unrecognized qualified absence kind")
        record = {"kind": kind, "source_ref": _required(source_ref, "source_ref"),
                  "reason": _required(reason, "reason")}
        if provenance_sha256 is not None:
            if not isinstance(provenance_sha256, str) or len(provenance_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in provenance_sha256):
                raise ValueError("provenance_sha256 requires 64 hexadecimal characters")
            record["provenance_sha256"] = provenance_sha256.lower()
        self.qualified_absences.append(record)
        self._event("QUALIFIED_ABSENCE_RECORDED", record)
        return deepcopy(record)

    def close_action(self, *, scope: str, decision: str, reason: str, reviewer: str) -> dict[str, str]:
        if self.action_state == "ACTION_CLOSED":
            raise ValueError("active action closure must be reopened before a new closure")
        record = {"scope": _required(scope, "scope"), "decision": _required(decision, "decision"),
                  "reason": _required(reason, "reason"), "reviewer": _required(reviewer, "reviewer"),
                  "epistemic_state_at_decision": self.epistemic_state}
        self.action_closures.append(record)
        self._event("LOCAL_ACTION_CLOSED", record)
        return deepcopy(record)

    def provisionally_stabilize(self, *, test_scope: str, reviewer: str) -> dict[str, str]:
        if not self.supporting or self.refuting:
            raise ValueError("support and no recorded counterevidence required for provisional stability")
        record = {"test_scope": _required(test_scope, "test_scope"),
                  "reviewer": _required(reviewer, "reviewer"),
                  "support_count": str(len(self.supporting))}
        self.stability_reviews.append(record)
        self._event("PROVISIONAL_STABILITY_RECORDED", record)
        return deepcopy(record)

    def reopen(self, *, trigger: str, source_ref: str, reason: str) -> dict[str, str]:
        if self.action_state != "ACTION_CLOSED":
            raise ValueError("only an active action closure may be reopened")
        if trigger not in REOPEN_TRIGGERS:
            raise ValueError("unrecognized reopening trigger")
        record = {"trigger": trigger, "source_ref": _required(source_ref, "source_ref"),
                  "reason": _required(reason, "reason")}
        self.reopenings.append(record)
        self._event("LOCAL_ACTION_REOPENED", record)
        return deepcopy(record)

    def snapshot(self) -> dict[str, Any]:
        return {"schema": SCHEMA, "claim_id": self.claim_id, "original_text": self.original_text,
                "source_ref": self.source_ref, "expression_kind": self.expression_kind,
                "epistemic_state": self.epistemic_state, "action_state": self.action_state,
                "global_closure": False, "supporting": deepcopy(self.supporting),
                "refuting": deepcopy(self.refuting), "action_closures": deepcopy(self.action_closures),
                "reopenings": deepcopy(self.reopenings), "stability_reviews": deepcopy(self.stability_reviews),
                "qualified_absences": deepcopy(self.qualified_absences),
                "event_log": deepcopy(self.event_log)}


def create_claim(claim_id: str, original_text: str, source_ref: str, *, expression_kind: str = "TEXT") -> Claim:
    _required(claim_id, "claim_id")
    _required(source_ref, "source_ref")
    if not isinstance(original_text, str):
        raise ValueError("original_text must be a string")
    if expression_kind not in {"TEXT", "SILENCE", "GESTURE", "IMAGE", "AUDIO", "OTHER"}:
        raise ValueError("invalid expression_kind")
    claim = Claim(claim_id=claim_id, original_text=original_text,
                  source_ref=source_ref, expression_kind=expression_kind)
    claim._event("CLAIM_PRESERVED", {"source_ref": source_ref,
                                    "original_text_sha256": sha256(original_text.encode("utf-8")).hexdigest(),
                                    "expression_kind": expression_kind})
    return claim


def promote_causal_relation(*, relation_id: str, from_relation: str, to_relation: str,
                            evidence: list[str], assumptions: list[str],
                            confounders_considered: list[str], reviewed_by: list[str],
                            timestamp: str) -> dict[str, Any]:
    _required(relation_id, "relation_id")
    if from_relation != "associated_with" or to_relation != "causal_hypothesis":
        raise ValueError("only a documented causal hypothesis may be proposed from association")
    for name, values in (("evidence", evidence), ("assumptions", assumptions),
                         ("confounders_considered", confounders_considered), ("reviewed_by", reviewed_by)):
        if not isinstance(values, list) or not values or not all(isinstance(x, str) and x.strip() for x in values):
            raise ValueError(f"{name} requires nonempty list of text")
    _required(timestamp, "timestamp")
    return {"relation_id": relation_id, "from_relation": from_relation,
            "to_relation": to_relation, "evidence": list(evidence), "assumptions": list(assumptions),
            "confounders_considered": list(confounders_considered), "reviewed_by": list(reviewed_by),
            "timestamp": timestamp, "causality_verified": False, "source_relation_retained": True}


def verify_event_chain(snapshot: dict[str, Any]) -> bool:
    previous = None
    for index, event in enumerate(snapshot.get("event_log", [])):
        if event.get("index") != index or event.get("previous_hash") != previous:
            return False
        body = {k: event[k] for k in ("index", "kind", "detail", "previous_hash")}
        if _digest(body) != event.get("event_hash"):
            return False
        previous = event["event_hash"]
    return True


def install_runtime_bridge(runtime_class: type) -> dict[str, Any]:
    """Add an explicit factory to MILK's research runtime without replacing methods."""
    name = "create_nonclosure_claim_v2"
    if hasattr(runtime_class, name):
        raise RuntimeError("existing runtime interface must not be replaced")

    def factory(self, claim_id: str, original_text: str, source_ref: str,
                *, expression_kind: str = "TEXT") -> Claim:
        return create_claim(claim_id, original_text, source_ref,
                            expression_kind=expression_kind)

    setattr(runtime_class, name, factory)
    return {"installed_interface": name, "existing_methods_replaced": False,
            "persistent_storage_installed": False, "external_authority": False}
