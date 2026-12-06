"""MILK — Fronteira de publicação curatorial, em isolamento (fail-closed).

A autorização não pode nascer de metadados autocertificados. O manifesto
representa a prova aprovada pelo Abóbora Bureau; a autenticidade das assinaturas
tem de ser confirmada pelo repositório soberano antes de fornecer o manifesto.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import os
from typing import Any

PRIVATE_KEYS = frozenset({
    "raw_content","raw_text","raw_memory","raw_testimony","testimony_raw",
    "original_record","original_transcript","transcript_raw","source_original",
    "private_geometry","exact_geometry","raw_geometry","informant_location",
    "coordinates","latitude","longitude","nif","email","phone","telefone",
    "morada","address","ip_address","private_note","identity_document",
    "personal_identifier","private_attachment","private_media","secret",
    "token","api_key","access_token","password","auth_token",
})
def _unsafe_keys(value: Any)->set[str]:
    found=set()
    if isinstance(value,dict):
        for k,v in value.items():
            key=str(k).strip().casefold()
            if key in PRIVATE_KEYS or key.startswith(("private_","raw_","secret_","token_")):
                found.add(key)
            found.update(_unsafe_keys(v))
    elif isinstance(value,(list,tuple)):
        for item in value:found.update(_unsafe_keys(item))
    return found

def artwork_digest(payload:dict[str,Any])->str:
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,
         separators=(",",":"),allow_nan=False).encode("utf-8")).hexdigest()

def evaluate_public_release(*,payload:dict[str,Any]|None,
                            manifest:dict[str,Any]|None,
                            provenance_ok:bool,
                            rights_ok:bool,
                            personal_contribution:bool=False,
                            consent:bool=False)->dict[str,Any]:
    blockers=[]
    if not isinstance(payload,dict) or not payload:
        blockers.append("PUBLIC_ARTWORK_REQUIRED")
    if not isinstance(manifest,dict):
        blockers.append("ABOBORA_RELEASE_MANIFEST_REQUIRED")
    if not provenance_ok:blockers.append("PROVENANCE_NOT_VERIFIED")
    if not rights_ok:blockers.append("RIGHTS_NOT_VERIFIED")
    if personal_contribution and not consent:blockers.append("PERSONAL_CONSENT_MISSING")
    if isinstance(payload,dict):
        if _unsafe_keys(payload):blockers.append("PRIVATE_FIELDS_IN_PUBLIC_ARTWORK")
        if payload.get("visibility") not in ("public","publica","PUBLIC_APPROVED"):
            blockers.append("PUBLIC_ARTWORK_VISIBILITY_NOT_APPROVED")
    if isinstance(manifest,dict):
        required_true=("curatorial_scrutiny","artistic_transformation_verified",
          "privacy_review_accepted","rights_reviewed","provenance_reviewed",
          "legal_basis_for_publication_verified","community_rights_reviewed",
          "release_authorized")
        for key in required_true:
            if manifest.get(key) is not True:blockers.append("MISSING_"+key.upper())
        for key in ("community_veto_active","data_subject_revocation_active",
                    "original_content_included","private_layer_export_requested"):
            if manifest.get(key) is not False:blockers.append("UNSAFE_"+key.upper())
        if manifest.get("object_kind")!="CURATED_PUBLIC_ARTWORK":
            blockers.append("NOT_CURATED_ARTWORK")
        if not manifest.get("curatorial_device_id"):
            blockers.append("CURATORIAL_DEVICE_NOT_IDENTIFIED")
        try:digest=artwork_digest(payload)
        except (ValueError,TypeError,OverflowError):digest=None
        if digest is None or manifest.get("artwork_sha256")!=digest:
            blockers.append("RELEASE_HASH_MISMATCH")
        # Cryptographically verify the whole release manifest: never trust
        # a self-declared "verified" boolean. Key must be provisioned privately
        # by the authorised Abóbora Bureau operator, not by the submitted form.
        raw_key = os.environ.get("MILK_ABOBORA_RELEASE_HMAC_KEY", "")
        supplied_mac = manifest.get("release_mac")
        if (len(raw_key.encode("utf-8")) < 32 or not isinstance(supplied_mac,str)):
            blockers.append("TRUSTED_RELEASE_SIGNATURE_UNAVAILABLE")
        else:
            signed={k:v for k,v in manifest.items() if k!="release_mac"}
            try:
                encoded=json.dumps(signed,ensure_ascii=False,sort_keys=True,
                    separators=(",",":"),allow_nan=False).encode("utf-8")
                expected=hmac.new(raw_key.encode("utf-8"),encoded,hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected,supplied_mac):
                    blockers.append("RELEASE_SIGNATURE_INVALID")
            except (ValueError,TypeError,OverflowError):
                blockers.append("RELEASE_SIGNATURE_MALFORMED")
        approvals=manifest.get("human_approvals")
        if not isinstance(approvals,list) or len(approvals)<2:
            blockers.append("TWO_DISTINCT_APPROVALS_REQUIRED")
        else:
            accepted=set()
            rejected=False
            for review in approvals:
                if not isinstance(review,dict):
                    rejected=True;continue
                rid=review.get("reviewer_id")
                if review.get("approved") is False:
                    rejected=True
                if (isinstance(rid,str) and rid.strip() and
                    review.get("approved") is True and
                    review.get("reviewer_authorized") is True and
                    review.get("artwork_sha256")==digest):
                    accepted.add(rid)
            if rejected:blockers.append("HUMAN_REJECTION")
            if len(accepted)<2:blockers.append("TWO_DISTINCT_APPROVALS_SAME_HASH_REQUIRED")
    return {"default":"DENY","can_publish":not blockers,"blockers":sorted(set(blockers)),
            "external_transmission_performed":False,
            "approval_verification":"REQUIRES_TRUSTED_ABOBORA_RECORD"}
