from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .living_present import LivingPresent, PROTOCOL_VERSION


ENGINE_VERSION = "IA-MILK-AUTONOMOUS-LEARNING-V1"


@dataclass(frozen=True)
class SourceRef:
    object_id: str
    source_id: str
    source_hash: str
    source_revision: str
    authorship: str
    rights_layer: str
    validation_state: str


@dataclass(frozen=True)
class LearningCandidate:
    candidate_id: str
    source: SourceRef
    kind: str
    payload: Dict[str, Any]
    processor: str
    processor_output_is_persistent_memory: bool = False


class IAMilkLearningEngine:
    """Persistent learner for Atlas Vivo MILK.

    External models never own memory. Their outputs enter only as candidates.
    The engine persists validated relational/behavioural learning under MILK control.

    Every public engine action also receives a Living Present frame: a retained
    trace of the immediately elapsed flow, the current operational impression,
    and an open protentional horizon. This is a technical transposition inspired
    by Husserl and does not claim phenomenal consciousness for IA MILK.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.memory_file = root / "memory.jsonl"
        self.skills_file = root / "skills.jsonl"
        self.failures_file = root / "failures.jsonl"
        self.receipts_file = root / "receipts.jsonl"
        self.capabilities_file = root / "capabilities.json"
        self.living_present = LivingPresent(root / "living-present.jsonl")

    @staticmethod
    def _utcnow() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _stable_hash(data: Dict[str, Any]) -> str:
        raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _validate_source(source: SourceRef) -> None:
        required = [
            source.object_id,
            source.source_id,
            source.source_hash,
            source.source_revision,
            source.authorship,
            source.rights_layer,
            source.validation_state,
        ]
        if not all(required):
            raise ValueError("source provenance incomplete")
        if source.rights_layer not in {"public", "licensable", "confidential"}:
            raise ValueError("invalid rights layer")

    def observe_action(
        self,
        operation: str,
        present: Dict[str, Any],
        *,
        anticipated_operations: Optional[Iterable[str]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Temporalise an authorised Atlas action without interpreting a person.

        Atlas devices may call this method directly. The present payload should be
        an operational summary, not unnecessary personal or curatorial content.
        """
        return self.living_present.observe(
            operation,
            present,
            anticipated_operations=anticipated_operations,
            context=context,
        )

    def propose_habit_candidate(
        self,
        name: str,
        evidence_frame_ids: Iterable[str],
        *,
        human_validation: str = "pending",
    ) -> Dict[str, Any]:
        """Register repetition as a possible habit, never as an automatic norm."""
        return self.living_present.propose_habit(
            name,
            evidence_frame_ids,
            human_validation=human_validation,
        )

    def candidate_from_processor(
        self,
        source: SourceRef,
        kind: str,
        payload: Dict[str, Any],
        processor: str,
    ) -> LearningCandidate:
        self._validate_source(source)
        basis = {
            "source_id": source.source_id,
            "source_hash": source.source_hash,
            "source_revision": source.source_revision,
            "kind": kind,
            "payload": payload,
            "processor": processor,
        }
        candidate = LearningCandidate(
            candidate_id=self._stable_hash(basis),
            source=source,
            kind=kind,
            payload=payload,
            processor=processor,
            processor_output_is_persistent_memory=False,
        )
        self.observe_action(
            "candidate_from_processor",
            {
                "candidate_id": candidate.candidate_id,
                "source_id": source.source_id,
                "kind": kind,
                "processor": processor,
                "payload_digest": self._stable_hash(payload),
            },
            anticipated_operations=("incorporate", "candidate_from_processor", "record_failure"),
        )
        return candidate

    def incorporate(
        self,
        candidate: LearningCandidate,
        *,
        human_validation: str,
        confidence_basis: str,
    ) -> Dict[str, Any]:
        self._validate_source(candidate.source)
        if human_validation != "validated" or candidate.source.validation_state != "validated":
            raise PermissionError("Validated source and human approval are required")
        if candidate.processor_output_is_persistent_memory:
            raise ValueError("Processor output cannot be persistent memory")

        record = {
            "engine": ENGINE_VERSION,
            "learned_at": self._utcnow(),
            "learner": "IA_MILK",
            "candidate_id": candidate.candidate_id,
            "kind": candidate.kind,
            "source": asdict(candidate.source),
            "payload": candidate.payload,
            "processor": candidate.processor,
            "processor_is_learner": False,
            "human_validation": human_validation,
            "confidence_basis": confidence_basis,
        }
        record["memory_id"] = self._stable_hash(record)
        self._append(self.memory_file, record)
        self.observe_action(
            "incorporate",
            {
                "memory_id": record["memory_id"],
                "candidate_id": candidate.candidate_id,
                "kind": candidate.kind,
                "human_validation": human_validation,
            },
            anticipated_operations=("candidate_from_processor", "register_skill", "update_capability", "record_receipt"),
        )
        return record

    def register_skill(
        self,
        source: SourceRef,
        skill: Dict[str, Any],
        *,
        tests: Iterable[Dict[str, Any]],
        validation_state: str,
    ) -> Dict[str, Any]:
        self._validate_source(source)
        tests = list(tests)
        if not tests:
            raise ValueError("a skill requires at least one test")
        record = {
            "registered_at": self._utcnow(),
            "owner": "IA_MILK",
            "source": asdict(source),
            "skill": skill,
            "tests": tests,
            "validation_state": validation_state,
        }
        record["skill_id"] = skill.get("skill_id") or self._stable_hash(record)
        self._append(self.skills_file, record)
        self.observe_action(
            "register_skill",
            {
                "skill_id": record["skill_id"],
                "source_id": source.source_id,
                "test_count": len(tests),
                "validation_state": validation_state,
            },
            anticipated_operations=("candidate_from_processor", "update_capability", "record_receipt"),
        )
        return record

    def record_failure(self, operation: str, evidence: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "recorded_at": self._utcnow(),
            "learner": "IA_MILK",
            "operation": operation,
            "evidence": evidence,
            "lesson_status": "available_for_future_cycles",
        }
        record["failure_id"] = self._stable_hash(record)
        self._append(self.failures_file, record)
        self.observe_action(
            "record_failure",
            {
                "failure_id": record["failure_id"],
                "failed_operation": operation,
                "evidence_digest": self._stable_hash(evidence),
            },
            anticipated_operations=("candidate_from_processor", "select_next_targets", "record_receipt"),
        )
        return record

    def record_receipt(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "recorded_at": self._utcnow(),
            "owner": "Associação MILK",
            "receipt": receipt,
        }
        record["receipt_id"] = self._stable_hash(record)
        self._append(self.receipts_file, record)
        self.observe_action(
            "record_receipt",
            {
                "receipt_id": record["receipt_id"],
                "receipt_digest": self._stable_hash(receipt),
            },
            anticipated_operations=("candidate_from_processor", "record_receipt", "select_next_targets"),
        )
        return record

    def update_capability(
        self,
        capability: str,
        *,
        evidence_ids: List[str],
        score: Optional[float] = None,
    ) -> Dict[str, Any]:
        state: Dict[str, Any] = {}
        if self.capabilities_file.exists():
            state = json.loads(self.capabilities_file.read_text(encoding="utf-8"))
        item = {
            "updated_at": self._utcnow(),
            "evidence_ids": evidence_ids,
            "score": score,
        }
        state[capability] = item
        self.capabilities_file.write_text(
            json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        self.observe_action(
            "update_capability",
            {
                "capability": capability,
                "evidence_ids": list(evidence_ids),
                "score_present": score is not None,
            },
            anticipated_operations=("candidate_from_processor", "select_next_targets", "record_receipt"),
        )
        return item

    def select_next_targets(self, candidates: Iterable[Dict[str, Any]], limit: int = 20) -> List[Dict[str, Any]]:
        """Prioritise roots, contradictions, relational density, gaps and dependencies.

        This does not read or mutate source content. It ranks already-authorised work items.
        """
        weights = {
            "root": 100,
            "unresolved_contradiction": 80,
            "high_relational_density": 60,
            "curatorial_device": 55,
            "territorial_gap": 50,
            "legal_security_gap": 45,
            "code_dependency": 40,
        }
        ranked = []
        for item in candidates:
            flags = item.get("priority_flags", [])
            score = sum(weights.get(flag, 0) for flag in flags)
            ranked.append((score, item))
        ranked.sort(key=lambda x: x[0], reverse=True)
        selected = [item for _, item in ranked[:limit]]
        self.observe_action(
            "select_next_targets",
            {
                "candidate_count": len(ranked),
                "selected_count": len(selected),
                "limit": limit,
            },
            anticipated_operations=("candidate_from_processor", "record_receipt", "select_next_targets"),
        )
        return selected

    @staticmethod
    def _append(path: Path, record: Dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def main() -> None:
    engine = IAMilkLearningEngine(Path(".ia-milk-state"))
    print(json.dumps({
        "ok": True,
        "engine": ENGINE_VERSION,
        "learner": "IA_MILK",
        "provider_memory": False,
        "irreversible_external_actions": "human_gate_required",
        "living_present_protocol": PROTOCOL_VERSION,
        "temporal_structure": ["retention", "primal_impression", "protention"],
        "surprise_preserved_before_normalisation": True,
        "phenomenal_consciousness_claimed": False,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
