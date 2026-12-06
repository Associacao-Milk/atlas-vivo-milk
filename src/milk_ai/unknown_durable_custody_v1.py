"""MILK-owned, opt-in durable custody for unknown items.

This store records literal evidence. It never trains a model, decides truth,
deletes an item, or transfers MILK cognitive authority to another system.
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from milk_ai.governed_memory_write_v2 import evaluate_write, govern_payload
from milk_ai.unknown_custody_v1 import UnknownItem


SCHEMA = "milk.unknown_custody.durable.v1"


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _path(path, *, writable):
    candidate = Path(path).absolute()
    if candidate.suffix.lower() != ".sqlite":
        raise ValueError("SQLITE_PATH_REQUIRED")
    for part in (candidate, *candidate.parents):
        if part.exists() and (part.is_symlink() or getattr(part, "is_junction", lambda: False)()):
            raise ValueError("LINKED_CUSTODY_PATH")
    if not candidate.parent.is_dir():
        raise ValueError("EXISTING_CUSTODY_PARENT_REQUIRED")
    if candidate.exists() and not candidate.is_file():
        raise ValueError("REGULAR_CUSTODY_DATABASE_REQUIRED")
    if not writable and not candidate.is_file():
        raise FileNotFoundError(candidate)
    return candidate


def _validated_event(item, source_ref):
    if not isinstance(item, UnknownItem):
        raise TypeError("UNKNOWN_ITEM_REQUIRED")
    if not isinstance(source_ref, str) or not source_ref.strip():
        raise ValueError("SOURCE_REFERENCE_REQUIRED")
    if not isinstance(item.term, str) or not item.term.strip():
        raise ValueError("UNKNOWN_TERM_REQUIRED")
    if not isinstance(item.introduced_by, str) or not item.introduced_by.strip():
        raise ValueError("INTRODUCER_REQUIRED")
    if not isinstance(item.risk_of_misreading, (int, float)) or not math.isfinite(item.risk_of_misreading):
        raise ValueError("FINITE_MISREADING_RISK_REQUIRED")
    if not 0 <= item.risk_of_misreading <= 1:
        raise ValueError("MISREADING_RISK_RANGE")
    event = {"schema": SCHEMA, "source_ref": source_ref, "item": asdict(item)}
    _canonical(event)
    if isinstance(item.context, str):
        try:
            parsed_context = json.loads(item.context)
        except (ValueError, TypeError):
            parsed_context = None
        if parsed_context is not None:
            context_gate = evaluate_write({"context_record": parsed_context}, "CAPTURE", "OBSERVED")
            if not context_gate.allowed:
                raise PermissionError("CONTEXT_CAPTURE_POLICY_REJECTED")
    allowed, governed, _ = govern_payload(event, "CAPTURE", "OBSERVED")
    if not allowed:
        raise PermissionError("UNKNOWN_CAPTURE_POLICY_REJECTED")
    return governed


def store_unknown(item: UnknownItem, database, *, source_ref: str):
    """Append an immutable version and return its durable identifier."""
    governed = _validated_event(item, source_ref)
    payload = _canonical(governed)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    path = _path(database, writable=True)
    with closing(sqlite3.connect(path, timeout=15)) as con:
        con.execute("PRAGMA synchronous=FULL")
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS unknown_items (
                id TEXT PRIMARY KEY,
                term TEXT NOT NULL,
                source_ref TEXT NOT NULL,
                created_utc TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL
            )""")
            con.execute("CREATE INDEX IF NOT EXISTS unknown_items_term ON unknown_items(term)")
            con.execute(
                "INSERT OR IGNORE INTO unknown_items VALUES (?,?,?,?,?,?)",
                (digest, item.term, source_ref, datetime.now(timezone.utc).isoformat(), payload, digest),
            )
    if _canonical(read_unknown(path, digest)) != payload:
        raise ValueError("UNKNOWN_ITEM_ROUNDTRIP_MISMATCH")
    return {"id": digest, "state": "DURABLY_RECORDED", "database": str(path),
            "source_ref": source_ref, "production_authority": False,
            "publication_permission": False, "model_training_executed": False}


def read_unknown(database, item_id: str):
    """Reopen an exact version and verify its content hash before returning it."""
    if not isinstance(item_id, str) or len(item_id) != 64 or any(c not in "0123456789abcdef" for c in item_id):
        raise ValueError("UNKNOWN_ITEM_ID_REQUIRED")
    path = _path(database, writable=False)
    for suffix in ("-wal", "-journal"):
        sidecar = Path(str(path) + suffix)
        if sidecar.is_symlink() or getattr(sidecar, "is_junction", lambda: False)():
            raise ValueError("LINKED_CUSTODY_SIDECAR")
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("ACTIVE_CUSTODY_SIDECAR")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=15)) as con:
        con.execute("PRAGMA query_only=ON")
        row = con.execute("SELECT payload_json,payload_sha256 FROM unknown_items WHERE id=?", (item_id,)).fetchone()
    if row is None:
        raise KeyError("UNKNOWN_ITEM_NOT_FOUND")
    actual = hashlib.sha256(row[0].encode("utf-8")).hexdigest()
    if actual != item_id or row[1] != item_id:
        raise ValueError("UNKNOWN_ITEM_INTEGRITY_MISMATCH")
    record = json.loads(row[0])
    if record.get("schema") != SCHEMA:
        raise ValueError("UNKNOWN_CUSTODY_SCHEMA_MISMATCH")
    return record
