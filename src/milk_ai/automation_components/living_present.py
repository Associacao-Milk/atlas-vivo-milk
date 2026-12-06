from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .reference_constellation import ReferenceConstellation


PROTOCOL_VERSION = "IA-MILK-LIVING-PRESENT-1.0"


@dataclass(frozen=True)
class RetainedTrace:
    frame_id: str
    operation: str
    recorded_at: str
    present_digest: str


class LivingPresent:
    """Technical temporal framing for IA MILK actions.

    This is an engineering transposition inspired by Husserl's
    retention / primal-impression / protention structure. It does not
    claim phenomenal consciousness for the system.

    Every frame also carries an internal reference constellation. Authors
    operate as conceptual lenses, never as personas, voices or style models.
    """

    def __init__(self, path: Path, retention_depth: int = 3) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.retention_depth = max(1, int(retention_depth))
        self.reference_constellation = ReferenceConstellation()

    @staticmethod
    def _utcnow() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _stable_hash(data: Any) -> str:
        raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _recent(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("record_type") == "living_present_frame":
                rows.append(row)
        depth = self.retention_depth if limit is None else max(0, int(limit))
        return rows[-depth:]

    def observe(
        self,
        operation: str,
        present: Dict[str, Any],
        *,
        anticipated_operations: Optional[Iterable[str]] = None,
        context: Optional[Dict[str, Any]] = None,
        reference_signals: Optional[Iterable[str]] = None,
    ) -> Dict[str, Any]:
        if not operation or not str(operation).strip():
            raise ValueError("operation is required")
        if not isinstance(present, dict):
            raise ValueError("present must be a dict")

        recent = self._recent()
        retained: List[Dict[str, Any]] = []
        for row in recent:
            retained.append({
                "frame_id": row["frame_id"],
                "operation": row["operation"],
                "recorded_at": row["recorded_at"],
                "present_digest": row["primal_impression"]["digest"],
            })

        previous_horizon: List[str] = []
        if recent:
            previous_horizon = list(recent[-1].get("protention", {}).get("anticipated_operations") or [])

        if not previous_horizon:
            unexpected_state = "not_assessed"
        elif operation in previous_horizon:
            unexpected_state = "within_explicit_horizon"
        else:
            unexpected_state = "deviation_from_explicit_horizon"

        anticipated = sorted({str(x).strip() for x in (anticipated_operations or []) if str(x).strip()})
        now = self._utcnow()
        digest = self._stable_hash(present)
        basis = {
            "protocol": PROTOCOL_VERSION,
            "recorded_at": now,
            "operation": str(operation),
            "present_digest": digest,
            "retention_frame_ids": [x["frame_id"] for x in retained],
            "anticipated_operations": anticipated,
        }
        frame_id = self._stable_hash(basis)

        reference_orientation = self.reference_constellation.orient(
            operation=str(operation),
            signals=reference_signals,
            unexpected_state=unexpected_state,
        )

        frame = {
            "record_type": "living_present_frame",
            "protocol": PROTOCOL_VERSION,
            "frame_id": frame_id,
            "recorded_at": now,
            "operation": str(operation),
            "retention": retained,
            "primal_impression": {
                "digest": digest,
                "present": present,
            },
            "protention": {
                "mode": "open_horizon",
                "anticipated_operations": anticipated,
                "closure_forbidden": True,
                "prediction_claimed": False,
            },
            "unexpected": {
                "state": unexpected_state,
                "previous_explicit_horizon": previous_horizon,
                "preserve_before_normalise": True,
                "automatic_explanation": False,
            },
            "reference_constellation": reference_orientation,
            "context": context or {},
            "phenomenal_consciousness_claimed": False,
            "automatic_publication": False,
            "irreversible_external_action": False,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(frame, ensure_ascii=False, sort_keys=True) + "\n")
        return frame

    def propose_habit(
        self,
        name: str,
        evidence_frame_ids: Iterable[str],
        *,
        human_validation: str = "pending",
    ) -> Dict[str, Any]:
        evidence = [str(x).strip() for x in evidence_frame_ids if str(x).strip()]
        if not name or not str(name).strip():
            raise ValueError("habit name is required")
        if len(evidence) < 2:
            raise ValueError("habit candidate requires at least two temporal frames")
        if human_validation not in {"pending", "validated", "rejected"}:
            raise ValueError("invalid human validation state")

        state = {
            "record_type": "habit_candidate",
            "protocol": PROTOCOL_VERSION,
            "recorded_at": self._utcnow(),
            "name": str(name),
            "evidence_frame_ids": evidence,
            "status": {
                "pending": "candidate",
                "validated": "human_validated",
                "rejected": "rejected",
            }[human_validation],
            "human_validation": human_validation,
            "automatic_norm": False,
            "automatic_publication": False,
            "profiling_allowed": False,
        }
        state["habit_id"] = self._stable_hash(state)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(state, ensure_ascii=False, sort_keys=True) + "\n")
        return state
