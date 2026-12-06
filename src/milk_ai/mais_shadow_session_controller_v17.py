from __future__ import annotations
import os, uuid
from datetime import datetime, timezone

FLAG="MILK_MAIS_PRIMACY_SHADOW"
KILL="MILK_KILL_SWITCH"

def open_session(subject="MILK"):
    if os.environ.get(KILL,"0")=="1":
        return {"decision":"BLOCK","reason":"KILL_SWITCH_ACTIVE"}
    sid=str(uuid.uuid4())
    os.environ[FLAG]="1"
    return {
      "decision":"SESSION_OPEN",
      "session_id":sid,
      "subject":subject,
      "opened_at":datetime.now(timezone.utc).isoformat(),
      "authority":"SHADOW_ONLY"
    }

def close_session(session):
    os.environ.pop(FLAG,None)
    return {
      "decision":"SESSION_CLOSED",
      "session_id":session.get("session_id"),
      "authority":"NONE"
    }
