from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone

ALLOWED_ACTIONS={
 "READ_ONLY_OBSERVATION",
 "SHADOW_DECISION",
 "NON_MUTATING_COMPARISON",
 "PROOF_RECEIPT_WRITE"
}

def make_envelope(*, subject, session_id, approved_by_human, allowed_actions, max_events=5):
    actions=sorted(set(allowed_actions))
    invalid=[x for x in actions if x not in ALLOWED_ACTIONS]
    body={
      "subject":subject,
      "session_id":session_id,
      "approved_by_human":bool(approved_by_human),
      "allowed_actions":actions,
      "max_events":int(max_events),
      "issued_at":datetime.now(timezone.utc).isoformat()
    }
    canonical=json.dumps(body,sort_keys=True,ensure_ascii=False,separators=(",",":"))
    body["envelope_sha256"]=hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if invalid:
        body["decision"]="REJECT"
        body["reason"]="ACTION_OUTSIDE_CANARY_SCOPE"
    elif not approved_by_human:
        body["decision"]="PENDING_HUMAN_APPROVAL"
    elif body["max_events"]<1 or body["max_events"]>5:
        body["decision"]="REJECT"
        body["reason"]="MAX_EVENTS_OUT_OF_RANGE"
    else:
        body["decision"]="APPROVED_BOUNDED_CANARY"
    return body

def authorize(envelope, *, subject, session_id, action, event_index):
    if envelope.get("decision")!="APPROVED_BOUNDED_CANARY":
        return {"decision":"BLOCK","reason":"ENVELOPE_NOT_APPROVED"}
    if envelope.get("subject")!=subject or envelope.get("session_id")!=session_id:
        return {"decision":"BLOCK","reason":"SUBJECT_OR_SESSION_MISMATCH"}
    if action not in set(envelope.get("allowed_actions",[])):
        return {"decision":"BLOCK","reason":"ACTION_NOT_ALLOWED"}
    if int(event_index) < 1 or int(event_index) > int(envelope.get("max_events",0)):
        return {"decision":"BLOCK","reason":"EVENT_LIMIT_EXCEEDED"}
    return {
      "decision":"ALLOW_BOUNDED_CANARY",
      "production_authority":False,
      "training_authority":False,
      "graph_mutation_authority":False
    }
