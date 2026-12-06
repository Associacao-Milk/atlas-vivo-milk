from __future__ import annotations

FORBIDDEN_OUTBOUND={
 "RAW_SOURCE_CODE","MODEL_WEIGHTS","PRIVATE_MEMORY","SECRETS",
 "PROPRIETARY_RULES","UNFILTERED_CURATORIAL_REGISTRY"
}

def export_view(payload: dict, requested_assets: list[str]) -> dict:
    blocked=sorted(set(requested_assets).intersection(FORBIDDEN_OUTBOUND))
    return {
      "message_type":"EXTERNAL_ADVISORY",
      "payload":payload,
      "requested_assets":requested_assets,
      "blocked_assets":blocked,
      "export_allowed":len(blocked)==0,
      "incoming_authority":"ADVISORY",
      "external_command_authority":False
    }
