"""Durable, host-bound CDP replay and freshness gate for the MAIS ingress.

Only envelope identifiers, sender and digest are stored. A host must choose a
MAIS-owned state path; this module never executes an advisory message.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from uuid import UUID


class ReplayLedger:
    def __init__(self, path: str | Path, *, max_age_seconds: int = 300,
                 future_skew_seconds: int = 30):
        if max_age_seconds <= 0 or future_skew_seconds < 0:
            raise ValueError("invalid freshness limits")
        self.path = Path(path)
        for component in (self.path, *self.path.parents):
            if component.exists() and (component.is_symlink() or getattr(component, "is_junction", lambda: False)()):
                raise ValueError("replay database path cannot traverse a link")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_age = timedelta(seconds=max_age_seconds)
        self.future_skew = timedelta(seconds=future_skew_seconds)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS seen (sender TEXT NOT NULL, message_id TEXT NOT NULL, body_sha256 TEXT NOT NULL, received_utc TEXT NOT NULL, PRIMARY KEY(sender,message_id))")
            db.execute("CREATE INDEX IF NOT EXISTS seen_received_utc_idx ON seen(received_utc)")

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

    def claim(self, sender: str, envelope: dict, *, now: datetime | None = None) -> bool:
        if not isinstance(sender, str) or not sender or not isinstance(envelope, dict):
            raise ValueError("trusted sender and validated envelope required")
        if envelope.get("sender") != sender:
            raise ValueError("sender mismatch")
        message_id = str(UUID(envelope["id"]))
        if message_id != envelope["id"]:
            raise ValueError("noncanonical message id")
        digest = envelope["sha256"]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("validated SHA-256 required")
        issued = datetime.fromisoformat(envelope["ts"])
        current = now if now is not None else datetime.now(timezone.utc)
        if issued.tzinfo is None or current.tzinfo is None:
            raise ValueError("timezone-aware timestamp required")
        issued = issued.astimezone(timezone.utc)
        current = current.astimezone(timezone.utc)
        if issued < current - self.max_age or issued > current + self.future_skew:
            return False
        with self._connect() as db:
            try:
                db.execute("BEGIN IMMEDIATE")
                # A message received before this cutoff cannot still satisfy
                # the timestamp window, even if originally future-dated by
                # the maximum permitted skew. Prune inside the same lock that
                # claims the new identifier.
                cutoff = (current - self.max_age - self.future_skew).isoformat()
                db.execute("DELETE FROM seen WHERE received_utc < ?", (cutoff,))
                db.execute("INSERT INTO seen VALUES (?,?,?,?)",
                           (sender, message_id, digest, current.isoformat()))
                return True
            except sqlite3.IntegrityError:
                db.rollback()
                return False
