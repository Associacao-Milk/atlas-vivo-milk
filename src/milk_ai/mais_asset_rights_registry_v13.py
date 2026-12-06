from __future__ import annotations

PACKAGING_STATES={
 "NON_SEPARABLE_CORE","SEPARABLE_INTERNAL","LICENSABLE_MODULE","LICENSABLE_ENGINE",
 "LICENSABLE_SYSTEM","OEM_COMPONENT","API_SERVICE","ENTERPRISE_FEATURE",
 "SOVEREIGN_DEPLOYMENT","RESEARCH_ONLY","NOT_FOR_EXTERNAL_DISTRIBUTION"
}
COMPATIBILITY_STATES={
 "COMPATIBLE","COMPATIBLE_WITH_OBLIGATIONS","REQUIRES_LEGAL_REVIEW",
 "INCOMPATIBLE_WITH_TARGET_PACKAGE","UNKNOWN_LICENSE"
}

def validate_asset(asset):
    reasons=[]
    if asset.get("packaging_state") not in PACKAGING_STATES:
        reasons.append("INVALID_PACKAGING_STATE")
    if not asset.get("owner_declared"):
        reasons.append("OWNER_DECLARATION_REQUIRED")
    if asset.get("transfer_by_automation") is not False:
        reasons.append("AUTOMATED_TITLE_TRANSFER_FORBIDDEN")
    return {"decision":"PASS" if not reasons else "REQUEST_REVIEW","reasons":reasons}

def license_compatibility(license_id, target_package, obligations_known):
    if not license_id:
        return "UNKNOWN_LICENSE"
    if not obligations_known:
        return "REQUIRES_LEGAL_REVIEW"
    return "COMPATIBLE_WITH_OBLIGATIONS"

def transfer_owner(*args, **kwargs):
    return {"decision":"BLOCK","reason":"OWNERSHIP_TRANSFER_REQUIRES_EXPLICIT_LEGAL_INSTRUMENT"}
