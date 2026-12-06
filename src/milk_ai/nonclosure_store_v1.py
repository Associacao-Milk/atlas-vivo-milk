"""Opt-in local persistence for the MILK non-closure ledger.

This store is separate from source archives and other MILK memories. It never
publishes, trains weights, or changes the existing epistemic state machine.
"""

from __future__ import annotations

from hashlib import sha256
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from typing import Any

from .nonclosure_engine_v2 import Claim, verify_event_chain


SCHEMA = "milk.episteme.nonclosure.store.v1"


def _serialized(snapshot: dict[str, Any]) -> str:
    return json.dumps(snapshot, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _restore(snapshot: dict[str, Any]) -> Claim:
    if snapshot.get("schema") != "milk.episteme.nonclosure.v2" or snapshot.get("global_closure") is not False:
        raise ValueError("invalid non-closure snapshot schema")
    if not verify_event_chain(snapshot):
        raise ValueError("epistemic event chain invalid")
    events = snapshot.get("event_log", [])
    if not events or events[0]["kind"] != "CLAIM_PRESERVED":
        raise ValueError("claim origin event missing")
    first = events[0]["detail"]
    if first.get("source_ref") != snapshot.get("source_ref") or first.get("expression_kind") != snapshot.get("expression_kind") or first.get("original_text_sha256") != sha256(snapshot["original_text"].encode("utf-8")).hexdigest():
        raise ValueError("claim origin mismatch")
    support = []
    refute = []
    closures = []
    reopenings = []
    stability = []
    absences = []
    for event in events[1:]:
        kind, detail = event["kind"], event["detail"]
        if kind == "EVIDENCE_ADDED":
            item = {k: detail[k] for k in ("source_ref", "source_sha256", "observation")}
            if detail["polarity"] == "SUPPORT":
                support.append(item)
            elif detail["polarity"] == "REFUTE":
                refute.append(item)
            else:
                raise ValueError("invalid evidence polarity")
        elif kind == "LOCAL_ACTION_CLOSED":
            closures.append(detail)
        elif kind == "LOCAL_ACTION_REOPENED":
            reopenings.append(detail)
        elif kind == "PROVISIONAL_STABILITY_RECORDED":
            stability.append(detail)
        elif kind == "QUALIFIED_ABSENCE_RECORDED":
            if detail.get("kind") not in {"UNKNOWN", "NOT_COLLECTED", "LOST", "WITHHELD", "NOT_APPLICABLE", "CONTESTED", "UNREADABLE", "NOT_YET_INTERPRETED", "DELIBERATELY_OPEN"}:
                raise ValueError("invalid qualified absence kind")
            absences.append(detail)
        else:
            raise ValueError("unknown epistemic event")
    if (support, refute, closures, reopenings, stability, absences) != (
        snapshot["supporting"], snapshot["refuting"], snapshot["action_closures"],
        snapshot["reopenings"], snapshot["stability_reviews"], snapshot.get("qualified_absences", [])):
        raise ValueError("materialized state disagrees with event history")
    claim = Claim(claim_id=snapshot["claim_id"], original_text=snapshot["original_text"],
                  source_ref=snapshot["source_ref"], expression_kind=snapshot["expression_kind"],
                  supporting=snapshot["supporting"], refuting=snapshot["refuting"],
                  action_closures=snapshot["action_closures"], reopenings=snapshot["reopenings"],
                  stability_reviews=snapshot["stability_reviews"], qualified_absences=snapshot.get("qualified_absences", []), event_log=snapshot["event_log"])
    legacy_unlabelled_expression = (
        snapshot.get("epistemic_state") == "UNKNOWN"
        and claim.epistemic_state == "OPEN"
        and snapshot["original_text"] == ""
        and snapshot["expression_kind"] in {"SILENCE", "GESTURE", "IMAGE", "AUDIO", "OTHER"}
        and not support and not refute
    )
    if (claim.epistemic_state != snapshot.get("epistemic_state") and not legacy_unlabelled_expression) or claim.action_state != snapshot.get("action_state"):
        raise ValueError("derived states disagree with stored snapshot")
    return claim


class NonClosureStore:
    def __init__(self, root: Path):
        root = Path(root)
        if root.exists() and root.is_symlink():
            raise ValueError("store root cannot be a symlink")
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "nonclosure.sqlite3"
        if self.path.exists() and self.path.is_symlink():
            raise ValueError("store database cannot be a symlink")
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS claims (claim_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, snapshot_json TEXT NOT NULL, snapshot_sha256 TEXT NOT NULL)")

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=15)
        try:
            db.execute("PRAGMA journal_mode=DELETE")
            db.execute("PRAGMA synchronous=FULL")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def save(self, claim: Claim, *, expected_revision: int = 0) -> int:
        if not isinstance(claim, Claim) or type(expected_revision) is not int or expected_revision < 0:
            raise ValueError("typed claim and nonnegative expected revision required")
        snapshot = claim.snapshot()
        _restore(snapshot)
        body = _serialized(snapshot)
        digest = sha256(body.encode("utf-8")).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT revision,snapshot_json,snapshot_sha256 FROM claims WHERE claim_id=?", (claim.claim_id,)).fetchone()
            if row is None:
                if expected_revision != 0:
                    raise ValueError("revision conflict: record absent")
                db.execute("INSERT INTO claims VALUES (?,?,?,?)", (claim.claim_id, 1, body, digest))
                return 1
            revision, old_body, old_digest = row
            if revision != expected_revision:
                raise ValueError("revision conflict")
            if sha256(old_body.encode("utf-8")).hexdigest() != old_digest:
                raise ValueError("stored snapshot hash mismatch")
            old = json.loads(old_body)
            _restore(old)
            old_events = old["event_log"]
            if snapshot["event_log"][:len(old_events)] != old_events or len(snapshot["event_log"]) <= len(old_events):
                raise ValueError("epistemic history cannot be rewritten or silently replaced")
            if (snapshot["source_ref"], snapshot["original_text"], snapshot["expression_kind"]) != (
                old["source_ref"], old["original_text"], old["expression_kind"]):
                raise ValueError("original expression cannot be rewritten")
            next_revision = revision + 1
            db.execute("UPDATE claims SET revision=?,snapshot_json=?,snapshot_sha256=? WHERE claim_id=?",
                       (next_revision, body, digest, claim.claim_id))
            return next_revision

    def load(self, claim_id: str) -> tuple[Claim, int] | None:
        if not isinstance(claim_id, str) or not claim_id.strip():
            raise ValueError("claim_id required")
        with self._connect() as db:
            row = db.execute("SELECT revision,snapshot_json,snapshot_sha256 FROM claims WHERE claim_id=?", (claim_id,)).fetchone()
        if row is None:
            return None
        revision, body, digest = row
        if sha256(body.encode("utf-8")).hexdigest() != digest:
            raise ValueError("stored snapshot hash mismatch")
        return _restore(json.loads(body)), revision


def install_runtime_bridge(runtime_class: type) -> dict[str, Any]:
    name = "open_nonclosure_store_v1"
    if hasattr(runtime_class, name):
        raise RuntimeError("existing runtime interface must not be replaced")

    def factory(self) -> NonClosureStore:
        state_dir = Path(self.state_dir).resolve(strict=True)
        root = state_dir / "data" / "milk_nonclosure_v2"
        if not root.resolve(strict=False).is_relative_to(state_dir):
            raise ValueError("store path escaped MILK state directory")
        return NonClosureStore(root)

    setattr(runtime_class, name, factory)
    return {"installed_interface": name, "existing_methods_replaced": False,
            "storage_authority": "LOCAL_EXPLICIT_ONLY", "external_authority": False}
