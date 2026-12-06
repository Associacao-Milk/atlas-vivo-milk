"""Local engineering candidate for exact-payload double-signature verification.

No publication, network, storage, model or cognition transfer. The host must
authenticate humans and supply its trusted signer resolver; event data cannot
replace that resolver. Cryptographic validity is not legal certification.
"""
from dataclasses import dataclass
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

DOMAIN=b'MAIS_EXACT_PAYLOAD_DUAL_SIGNATURE_V1\x00'
@dataclass(frozen=True)
class TrustedSigner:
    human_id:str
    key_id:str
    public_key:bytes
    asset_ids:frozenset
    authentication_expires:datetime
    revoked:bool=False
    actor_id:str|None=None

def stable(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def timestamp(value):
    if not isinstance(value,str):raise ValueError('EXPLICIT_TIME_REQUIRED')
    instant=datetime.fromisoformat(value.replace('Z','+00:00'))
    if instant.tzinfo is None:raise ValueError('TIMEZONE_REQUIRED')
    return instant.astimezone(timezone.utc)

def signing_bytes(statement):
    if not isinstance(statement,dict):raise ValueError('EXPLICIT_STATEMENT_REQUIRED')
    # This named serialization is a bounded Python contract, not an RFC8785 claim.
    return DOMAIN+json.dumps(statement,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def current_binding(state,asset_id):
    asset=state['assets'][asset_id]
    if asset.get('withdrawn') is not False:raise PermissionError('WITHDRAWN_OR_UNVERIFIED_WITHDRAWAL_STATE')
    if asset.get('classification')!='PUBLIC_CANDIDATE':raise PermissionError('NONPUBLIC_ASSET')
    if asset.get('preparation',{}).get('decision')!='READY_FOR_SEPARATE_PUBLICATION_AUTHORIZATION':
        raise PermissionError('CURRENT_PREPARATION_NOT_READY')
    if not asset.get('review'):raise PermissionError('REVIEW_REQUIRED')
    observed={k:v for k,v in asset.items() if k not in ('review','human_decision','preparation')}
    if asset['review'].get('asset_sha256')!=stable(observed):raise PermissionError('ASSET_CHANGED_SINCE_REVIEW')
    decision=asset.get('human_decision') or {}
    if decision.get('decision')!='APPROVE_PREPARATION' or decision.get('review_sha256')!=stable(asset['review']):
        raise PermissionError('EXACT_PREPARATION_DECISION_REQUIRED')
    return {'asset_id':asset_id,'version':asset['version'],'source_sha256':asset['source_sha256'],
        'review_sha256':stable(asset['review']),'asset_state_sha256':stable(asset)}

def verify(state,asset_id,payload,statement,signatures,*,resolve_trusted_signer,publication_context,now,revoked_authorizations=frozenset()):
    if not isinstance(payload,bytes):raise ValueError('EXACT_PAYLOAD_BYTES_REQUIRED')
    if not isinstance(statement,dict):raise ValueError('EXPLICIT_STATEMENT_REQUIRED')
    if not isinstance(now,datetime) or now.tzinfo is None:raise ValueError('TRUSTED_AWARE_CLOCK_REQUIRED')
    statement=deepcopy(statement);signatures=deepcopy(signatures)
    host_context=publication_context;publication_context=deepcopy(publication_context)
    if statement.get('schema')!='MAIS_EXACT_PAYLOAD_AUTHORIZATION_V1' or statement.get('operation')!='PUBLISH_EXACT_PAYLOAD':
        raise PermissionError('WRONG_AUTHORIZATION_PURPOSE')
    if not isinstance(publication_context,dict) or set(publication_context)!={'tenant_id','destination_id','operation_id'}:
        raise PermissionError('HOST_PUBLICATION_CONTEXT_REQUIRED')
    if any(not isinstance(v,str) or not v for v in publication_context.values()):raise ValueError('EXPLICIT_DESTINATION_SCOPE_REQUIRED')
    if statement.get('publication_context')!=publication_context:raise PermissionError('SIGNED_DESTINATION_SCOPE_MISMATCH')
    authorization_id=statement.get('authorization_id')
    if not isinstance(authorization_id,str) or not authorization_id or authorization_id in revoked_authorizations:
        raise PermissionError('AUTHORIZATION_MISSING_OR_REVOKED')
    if statement.get('binding')!=current_binding(state,asset_id):raise PermissionError('CURRENT_ASSET_BINDING_MISMATCH')
    if statement.get('payload_sha256')!=sha256(payload).hexdigest():raise PermissionError('EXACT_PAYLOAD_HASH_MISMATCH')
    if not timestamp(statement['valid_from'])<=now<timestamp(statement['valid_until']):
        raise PermissionError('AUTHORIZATION_NOT_CURRENT')
    if not isinstance(signatures,list) or len(signatures)!=2:raise PermissionError('EXACTLY_TWO_SIGNATURES_REQUIRED')
    humans=set();keys=set();message=signing_bytes(statement)
    for signature in signatures:
        if not isinstance(signature,dict):raise ValueError('SIGNATURE_ENVELOPE_REQUIRED')
        if any(not isinstance(signature.get(k),str) or not signature[k] for k in ('actor_id','key_id','signature_hex')):
            raise ValueError('EXPLICIT_SIGNATURE_FIELDS_REQUIRED')
        signer=resolve_trusted_signer(signature['actor_id'],signature['key_id'],asset_id,now)
        if not isinstance(signer,TrustedSigner):raise PermissionError('TRUSTED_SIGNER_RESOLUTION_REQUIRED')
        bound_actor=signer.actor_id if signer.actor_id is not None else signer.human_id
        if bound_actor!=signature['actor_id']:raise PermissionError('ACTOR_SIGNER_BINDING_MISMATCH')
        if signer.revoked or asset_id not in signer.asset_ids or signer.key_id!=signature['key_id']:
            raise PermissionError('SIGNER_SCOPE_KEY_OR_REVOCATION_DENIED')
        if not signer.human_id or signer.authentication_expires.tzinfo is None or signer.authentication_expires<=now:
            raise PermissionError('HUMAN_AUTHENTICATION_NOT_CURRENT')
        key_digest=sha256(signer.public_key).hexdigest()
        if signer.human_id in humans or key_digest in keys:raise PermissionError('TWO_DISTINCT_HUMANS_AND_KEYS_REQUIRED')
        Ed25519PublicKey.from_public_bytes(signer.public_key).verify(bytes.fromhex(signature['signature_hex']),message)
        humans.add(signer.human_id);keys.add(key_digest)
    if current_binding(state,asset_id)!=statement['binding']:raise PermissionError('STATE_CHANGED_DURING_VERIFICATION')
    if host_context!=publication_context:raise PermissionError('DESTINATION_CHANGED_DURING_VERIFICATION')
    if authorization_id in revoked_authorizations:raise PermissionError('AUTHORIZATION_REVOKED_DURING_VERIFICATION')
    return {'decision':'TWO_SIGNATURES_VERIFIED_FOR_EXACT_PAYLOAD_AND_CURRENT_BINDING',
        'authorization_id':authorization_id,'payload_sha256':statement['payload_sha256'],
        'binding':statement['binding'],'valid_until':statement['valid_until'],
        'publication_context':publication_context,
        'publication_executed':False,'legal_certification':False,
        'identity_verification_scope':'Host-trusted resolver required; this component does not establish real human identity or MFA.',
        'execution_condition':'Host must reverify at the actual publication boundary and enforce revocation and destination policy.'}
