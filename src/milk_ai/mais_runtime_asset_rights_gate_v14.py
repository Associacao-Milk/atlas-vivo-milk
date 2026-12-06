from __future__ import annotations
from milk_ai.mais_asset_rights_registry_v13 import validate_asset

def gate(event):
    asset=event.get("asset")
    if asset is None:
        return {"decision":"PASS","reason":"NO_ASSET_CHANGE","authority":"NONE"}
    return validate_asset(asset)
