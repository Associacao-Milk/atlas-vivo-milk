"""Candidate CIP binding to the existing security fabric, preserving native authority.

The caller supplies the actual fabric module. Identity authentication must happen
upstream; security_context itself is not proof of a logged-in human or MFA.
"""
from copy import deepcopy
from . import cip as cip

ACTION_MAP={'SUBMIT_CONTEXT_REVIEW_TRIGGER':'WRITE_SANDBOX_CANARY','SUBMIT_SOURCE_CORRECTION':'WRITE_SANDBOX_CANARY','REGISTER_ASSET':'WRITE_SANDBOX_CANARY','SUBMIT_REVIEW':'READ_AUTHORIZED_TEXT',
            'RECORD_HUMAN_DECISION':'WRITE_SANDBOX_CANARY','PREPARE_RELEASE':'EXPORT_SANDBOX_ARTIFACT',
            'WITHDRAW':'WRITE_SANDBOX_CANARY'}

class BoundCipSession:
    def __init__(self,fabric,mais_review):
        self.fabric=fabric;self.mais_review=mais_review;self.state=cip.initial_state()
        self.context=deepcopy(fabric.current_context())
    def execute(self,event):
        self.fabric.require_execution_context({'payload':{'_milk_security_context':self.context}})
        def authorize(actor,operation,asset_id):
            context=self.fabric.current_context()
            if actor!=context['subject']:return False
            if operation=='RECORD_HUMAN_DECISION' and context.get('role')!='OPERATOR':return False
            try:self.fabric.require_proposal_allowed(ACTION_MAP[operation],{'resource':asset_id})
            except (PermissionError,KeyError):return False
            return True
        updated,receipt=cip.transition(self.state,event,mais_review=self.mais_review,authorized_actor=authorize)
        self.state=updated
        return receipt

    def verify_publication_authorization(self,asset_id,payload,statement,signatures,*,
            resolve_trusted_signer,publication_context,clock,revoked_authorizations=frozenset()):
        """Host-injected identities/clock/policy; never publish or extend authority.

        These dependencies must not be derived from client request booleans.
        The result is internal verification, not a publication capability.
        """
        from .exact_payload_dual_signature import verify,current_binding
        self.fabric.require_execution_context({'payload':{'_milk_security_context':self.context}})
        self.fabric.require_proposal_allowed('READ_AUTHORIZED_TEXT',{'resource':asset_id})
        resolved=[]
        def retain_signer(actor,key,resource,instant):
            signer=resolve_trusted_signer(actor,key,resource,instant)
            resolved.append(signer)
            return signer
        receipt=verify(self.state,asset_id,payload,statement,signatures,
            resolve_trusted_signer=retain_signer,publication_context=publication_context,
            now=clock(),revoked_authorizations=revoked_authorizations)
        # A callback can replace session.state, rather than mutate the old object.
        if current_binding(self.state,asset_id)!=receipt['binding']:
            raise PermissionError('SESSION_STATE_CHANGED_DURING_SIGNATURE_VERIFICATION')
        if publication_context!=receipt['publication_context']:
            raise PermissionError('HOST_DESTINATION_CHANGED_DURING_SIGNATURE_VERIFICATION')
        from .exact_payload_dual_signature import timestamp
        checked_at=clock()
        if not timestamp(statement['valid_from'])<=checked_at<timestamp(receipt['valid_until']):
            raise PermissionError('AUTHORIZATION_EXPIRED_DURING_VERIFICATION')
        if any(s.authentication_expires<=checked_at for s in resolved):
            raise PermissionError('HUMAN_AUTHENTICATION_EXPIRED_DURING_VERIFICATION')
        if receipt['authorization_id'] in revoked_authorizations:
            raise PermissionError('AUTHORIZATION_REVOKED_DURING_VERIFICATION')
        self.fabric.require_execution_context({'payload':{'_milk_security_context':self.context}})
        self.fabric.require_proposal_allowed('READ_AUTHORIZED_TEXT',{'resource':asset_id})
        if current_binding(self.state,asset_id)!=receipt['binding']:
            raise PermissionError('SESSION_STATE_CHANGED_DURING_FINAL_HOST_GUARDS')
        if publication_context!=receipt['publication_context'] or receipt['authorization_id'] in revoked_authorizations:
            raise PermissionError('HOST_SCOPE_OR_REVOCATION_CHANGED_DURING_FINAL_GUARDS')
        return {**receipt,'verified_at':checked_at.isoformat(),'production_authority':False,'receipt_classification':'INTERNAL'}
