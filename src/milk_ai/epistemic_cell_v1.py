"""Additive [ENG] epistemic-cell contract for MILK.

This is deliberately a preservation structure, not a classifier, embedding,
truth engine, production engine, or training executor.  It retains distinct
appearances, conflicting material, qualified absences and silence without
turning any of them into an identity, consent, refusal, absence of evidence,
or conclusion.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any

SCHEMA = "milk.episteme.cell.v1"
RELATION_LADDER = (
    "associated_with", "precedes", "co_occurs_with", "mechanism_candidate",
    "causal_hypothesis", "intervention_supported", "counterfactual_supported",
)
REOPEN_TRIGGERS = frozenset({
    "new_evidence", "source_correction", "community_contestation", "legal_change",
    "territorial_change", "unexpected_event", "provenance_failure", "self_critique",
})


def _digest(value: Any) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} requires nonempty text")
    return value


def _record(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError(f"{name} requires a record")
    return deepcopy(value)


@dataclass
class EpistemicCell:
    cell_id: str
    trace_id: str
    phenomenon: str
    mode_of_appearance: str
    territorial_context: dict[str, Any]
    temporal_context: dict[str, Any]
    provenance: dict[str, Any]
    rights_state: dict[str, Any]
    privacy_state: dict[str, Any]
    relations: list[dict[str, Any]] = field(default_factory=list)
    supporting: list[dict[str, Any]] = field(default_factory=list)
    refuting: list[dict[str, Any]] = field(default_factory=list)
    qualified_absences: list[dict[str, Any]] = field(default_factory=list)
    contradiction_state: str = "OPEN"
    uncertainty_state: str = "OPEN"
    novelty_state: str = "UNASSESSED"
    retention: list[dict[str, Any]] = field(default_factory=list)
    protention: list[dict[str, Any]] = field(default_factory=list)
    surprise_events: list[dict[str, Any]] = field(default_factory=list)
    epistemic_state: str = "OPEN"
    perturbations: list[dict[str, Any]] = field(default_factory=list)
    derived_from: list[str] = field(default_factory=list)
    coexists_with: list[str] = field(default_factory=list)
    contradicts_with: list[str] = field(default_factory=list)
    reopen_triggers: list[dict[str, Any]] = field(default_factory=list)
    event_log: list[dict[str, Any]] = field(default_factory=list)

    def _event(self, kind: str, detail: dict[str, Any]) -> None:
        previous = self.event_log[-1]["event_hash"] if self.event_log else None
        body = {"index": len(self.event_log), "kind": kind,
                "detail": deepcopy(detail), "previous_hash": previous}
        self.event_log.append({**body, "event_hash": _digest(body)})

    def add_evidence(self, *, polarity: str, evidence: dict[str, Any]) -> None:
        if polarity not in {"SUPPORT", "REFUTE"}:
            raise ValueError("polarity must be SUPPORT or REFUTE")
        item = _record(evidence, "evidence")
        _text(item.get("source_ref"), "evidence.source_ref")
        _text(item.get("observation"), "evidence.observation")
        (self.supporting if polarity == "SUPPORT" else self.refuting).append(item)
        if self.supporting and self.refuting:
            self.contradiction_state = "PRESERVED"
            self.epistemic_state = "CONTRADICTED"
        elif polarity == "SUPPORT":
            self.epistemic_state = "SUPPORTED"
        else:
            self.epistemic_state = "REFUTED"
        self._event("EVIDENCE_PRESERVED", {"polarity": polarity, "evidence": item})

    def add_relation(self, relation: dict[str, Any]) -> None:
        item = _record(relation, "relation")
        level = item.get("relation_level", "associated_with")
        if level not in RELATION_LADDER:
            raise ValueError("relation_level is not in the causal ladder")
        if level != "associated_with" and not item.get("promotion_record"):
            raise ValueError("relation promotion requires a preserved promotion_record")
        if level in {"causal_hypothesis", "intervention_supported", "counterfactual_supported"}:
            promotion = _record(item["promotion_record"], "promotion_record")
            for key in ("evidence", "assumptions", "confounders_considered", "reviewed_by", "timestamp"):
                if not promotion.get(key):
                    raise ValueError(f"promotion_record.{key} required")
            item["causality_verified"] = False
        self.relations.append(item)
        self._event("RELATION_PRESERVED", item)

    def preserve_qualified_absence(self, absence: dict[str, Any]) -> None:
        item = _record(absence, "qualified_absence")
        _text(item.get("kind"), "qualified_absence.kind")
        _text(item.get("reason"), "qualified_absence.reason")
        self.qualified_absences.append(item)
        self._event("QUALIFIED_ABSENCE_PRESERVED", item)

    def preserve_silence(self, *, source_ref: str, context: dict[str, Any]) -> None:
        entry = {"expression_kind": "SILENCE", "source_ref": _text(source_ref, "source_ref"),
                 "context": _record(context, "silence.context"),
                 "means_absence_of_evidence": False, "means_consent": False,
                 "means_refusal": False, "means_unknown": False}
        self.retention.append(entry)
        self._event("SILENCE_PRESERVED_AS_EXPRESSION", entry)

    def register_reopen_trigger(self, *, trigger: str, detail: dict[str, Any]) -> None:
        if trigger not in REOPEN_TRIGGERS:
            raise ValueError("unrecognized reopen trigger")
        entry = {"trigger": trigger, "detail": _record(detail, "reopen.detail")}
        self.reopen_triggers.append(entry)
        self.epistemic_state = "REOPENED"
        self._event("REOPEN_TRIGGER_PRESERVED", entry)

    def snapshot(self) -> dict[str, Any]:
        return {"schema": SCHEMA, "cell_id": self.cell_id, "trace_id": self.trace_id,
                "phenomenon": self.phenomenon, "mode_of_appearance": self.mode_of_appearance,
                "territorial_context": deepcopy(self.territorial_context),
                "temporal_context": deepcopy(self.temporal_context), "relations": deepcopy(self.relations),
                "evidence": {"supporting": deepcopy(self.supporting), "refuting": deepcopy(self.refuting)},
                "qualified_absences": deepcopy(self.qualified_absences),
                "contradiction_state": self.contradiction_state, "uncertainty_state": self.uncertainty_state,
                "novelty_state": self.novelty_state, "retention": deepcopy(self.retention),
                "protention": deepcopy(self.protention), "surprise_events": deepcopy(self.surprise_events),
                "provenance": deepcopy(self.provenance), "rights_state": deepcopy(self.rights_state),
                "privacy_state": deepcopy(self.privacy_state), "epistemic_state": self.epistemic_state,
                "perturbations": deepcopy(self.perturbations), "derived_from": list(self.derived_from),
                "coexists_with": list(self.coexists_with), "contradicts_with": list(self.contradicts_with),
                "reopen_triggers": deepcopy(self.reopen_triggers), "event_log": deepcopy(self.event_log),
                "global_closure": False, "truth_verified": False, "identity_inferred": False,
                "production_authority": False, "training_authority": False, "embedding_role": "SIMILARITY_ADAPTER_ONLY"}


def create_epistemic_cell(*, cell_id: str, trace_id: str, phenomenon: str, mode_of_appearance: str,
                          territorial_context: dict[str, Any], temporal_context: dict[str, Any],
                          provenance: dict[str, Any], rights_state: dict[str, Any],
                          privacy_state: dict[str, Any]) -> EpistemicCell:
    cell = EpistemicCell(_text(cell_id, "cell_id"), _text(trace_id, "trace_id"),
                          _text(phenomenon, "phenomenon"), _text(mode_of_appearance, "mode_of_appearance"),
                          _record(territorial_context, "territorial_context"), _record(temporal_context, "temporal_context"),
                          _record(provenance, "provenance"), _record(rights_state, "rights_state"),
                          _record(privacy_state, "privacy_state"))
    cell._event("EPISTEMIC_CELL_CREATED", {"mode_of_appearance": cell.mode_of_appearance,
                                             "provenance": deepcopy(cell.provenance)})
    return cell


def verify_event_chain(snapshot: dict[str, Any]) -> bool:
    previous = None
    for index, event in enumerate(snapshot.get("event_log", [])):
        body = {key: event.get(key) for key in ("index", "kind", "detail", "previous_hash")}
        if event.get("index") != index or event.get("previous_hash") != previous or _digest(body) != event.get("event_hash"):
            return False
        previous = event["event_hash"]
    return True


def install_runtime_bridge(runtime_class: type) -> dict[str, Any]:
    name = "create_epistemic_cell_v1"
    if hasattr(runtime_class, name):
        raise RuntimeError("EXISTING_EPISTEMIC_CELL_INTERFACE_NOT_REPLACED")
    def factory(self, **kwargs: Any) -> EpistemicCell:
        return create_epistemic_cell(**kwargs)
    setattr(runtime_class, name, factory)
    return {"installed_interface": name, "existing_methods_replaced": False,
            "persistent_storage_installed": False, "external_authority": False,
            "automatic_execution": False}
