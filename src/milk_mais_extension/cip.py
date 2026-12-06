"""Executable candidate translating the recovered CIP design into a bounded state machine.

No network, storage mutation, publication or identity inference. Native MAIS review is
injected by the caller, so this component cannot silently replace the existing guards.
"""
from copy import deepcopy
from hashlib import sha256
import json

AGENTS = ('AGENT-01-ANI','AGENT-02-ANT','AGENT-03-ACF','AGENT-04-ACE',
          'AGENT-05-ACC','AGENT-06-AEE','AGENT-07-AOS')
OPERATIONS = {'REGISTER_ASSET','SUBMIT_REVIEW','RECORD_HUMAN_DECISION','PREPARE_RELEASE','WITHDRAW','SUBMIT_SOURCE_CORRECTION','SUBMIT_CONTEXT_REVIEW_TRIGGER'}

def stable(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def initial_state():
    return dict(schema='MAIS_CIP_ENGINEERING_CANDIDATE_V1',assets={},events={},receipts=[],
                publication_executed=False,production_authority=False)

def transition(state,event,*,mais_review,authorized_actor):
    """authorized_actor is a trusted boundary callback, not an event-supplied boolean."""
    original=deepcopy(state)
    if not isinstance(event,dict) or any(not isinstance(event.get(k),str) or not event[k] for k in ('id','actor','operation','asset_id')):
        raise ValueError('Explicit event, actor, operation and asset required')
    op=event['operation']
    if op not in OPERATIONS:raise ValueError('Unsupported operation remains a caller-custody item, never an automatic action')
    if authorized_actor(event['actor'],op,event['asset_id']) is not True:raise PermissionError('ACTOR_ACTION_RESOURCE_DENIED')
    fingerprint=stable(event)
    prior=state['events'].get(event['id'])
    if prior is not None:
        if prior!=fingerprint:raise ValueError('EVENT_ID_CONFLICT_RETAIN_BOTH_AT_CALLER')
        return deepcopy(state),dict(decision='IDEMPOTENT',executed=False)
    out=deepcopy(state);aid=event['asset_id']
    if op=='REGISTER_ASSET':
        if aid in out['assets']:raise ValueError('Use distinct version identity; do not overwrite an original')
        asset=deepcopy(event.get('asset',{}))
        for key in ('literal','source_sha256','source_ref','version','classification'):
            if not isinstance(asset.get(key),str):raise ValueError('Asset field missing:'+key)
        h=asset['source_sha256']
        if len(h)!=64 or any(c not in '0123456789abcdef' for c in h):raise ValueError('Invalid source SHA256')
        if asset['classification'] not in ('PUBLIC_CANDIDATE','INTERNAL','RESTRICTED','CONFIDENTIAL'):raise ValueError('Explicit data class required')
        asset.update(meaning_verified=False,inferred_identity=None,review=None,human_decision=None,withdrawn=False)
        out['assets'][aid]=asset;decision='REGISTERED_WITH_ORIGINAL_PRESERVED'
    else:
        if aid not in out['assets']:raise ValueError('Unknown asset: do not fabricate')
        asset=out['assets'][aid]
        if op=='WITHDRAW':
            asset['withdrawn']=True;decision='WITHDRAWN_PUBLICATION_BLOCKED'
        elif op=='SUBMIT_SOURCE_CORRECTION':
            expected_binding=dict(asset_id=aid,version=asset['version'],source_sha256=asset['source_sha256'])
            if event.get('asset_binding')!=expected_binding:
                raise PermissionError('CORRECTION_ASSET_BINDING_MISSING_OR_MISMATCHED')
            correction=deepcopy(event.get('correction'))
            if not isinstance(correction,dict):raise ValueError('EXPLICIT_SOURCE_CORRECTION_REQUIRED')
            for key in ('literal','literal_sha256','source_ref','source_sha256'):
                if not isinstance(correction.get(key),str) or not correction[key]:raise ValueError('Correction field missing:'+key)
            for key in ('literal_sha256','source_sha256'):
                value=correction[key]
                if len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('INVALID_CORRECTION_HASH:'+key)
            if sha256(correction['literal'].encode()).hexdigest()!=correction['literal_sha256']:
                raise PermissionError('CORRECTION_LITERAL_HASH_MISMATCH')
            relations=correction.get('contested_relations')
            if not isinstance(relations,list) or not relations or any(not isinstance(x,str) or not x for x in relations):
                raise ValueError('EXPLICIT_CONTESTED_RELATIONS_REQUIRED')
            correction.update(state='RECEIVED_REVIEW_REQUIRED',event_id=event['id'],actor=event['actor'],
                target_binding=expected_binding,meaning_verified=False,publication_authorized=False,
                prior_review=deepcopy(asset.get('review')),prior_human_decision=deepcopy(asset.get('human_decision')),
                prior_preparation=deepcopy(asset.get('preparation')))
            asset.setdefault('source_corrections',{})[event['id']]=correction
            asset['review']=None;asset['human_decision']=None
            asset['preparation']=dict(decision='REOPENED_SOURCE_CORRECTION',reasons=['NEW_SOURCE_CORRECTION_REQUIRES_REVIEW'],publication_executed=False)
            decision='SOURCE_CORRECTION_RECEIVED_ACTION_REOPENED'
        elif op=='SUBMIT_CONTEXT_REVIEW_TRIGGER':
            expected_binding=dict(asset_id=aid,version=asset['version'],source_sha256=asset['source_sha256'])
            if event.get('asset_binding')!=expected_binding:
                raise PermissionError('CONTEXT_TRIGGER_ASSET_BINDING_MISMATCH')
            trigger=deepcopy(event.get('trigger'))
            if not isinstance(trigger,dict):raise ValueError('EXPLICIT_CONTEXT_TRIGGER_REQUIRED')
            for key in ('kind','literal','literal_sha256','source_ref','source_sha256','affected_scope'):
                if not isinstance(trigger.get(key),str) or not trigger[key]:raise ValueError('Context field missing:'+key)
            for key in ('literal_sha256','source_sha256'):
                value=trigger[key]
                if len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('INVALID_CONTEXT_HASH:'+key)
            if sha256(trigger['literal'].encode()).hexdigest()!=trigger['literal_sha256']:
                raise PermissionError('CONTEXT_TRIGGER_LITERAL_HASH_MISMATCH')
            if trigger.get('affected_actions')!=['PREPARE_RELEASE']:
                raise ValueError('EXPLICIT_SUPPORTED_PREPARATION_SCOPE_REQUIRED')
            original_trigger=deepcopy(trigger)
            trigger.update(original_trigger=original_trigger,state='RECEIVED_CONTEXT_REVIEW_REQUIRED',
                event_id=event['id'],actor=event['actor'],target_binding=expected_binding,
                meaning_verified=False,normative_applicability_verified=False,publication_authorized=False,
                prior_review=deepcopy(asset.get('review')),prior_human_decision=deepcopy(asset.get('human_decision')),
                prior_preparation=deepcopy(asset.get('preparation')))
            asset.setdefault('context_review_triggers',{})[event['id']]=trigger
            asset['review']=None;asset['human_decision']=None
            asset['preparation']=dict(decision='REOPENED_CONTEXT_REVIEW',reasons=['NEW_CONTEXT_REQUIRES_SCOPED_REVIEW'],publication_executed=False)
            decision='CONTEXT_TRIGGER_RECEIVED_PREPARATION_REOPENED'
        elif op=='SUBMIT_REVIEW':
            observation=event.get('observation')
            if not isinstance(observation,dict):raise ValueError('Actual observation required')
            expected_binding=dict(asset_id=aid,version=asset['version'],source_sha256=asset['source_sha256'])
            if observation.get('asset_binding')!=expected_binding:
                raise PermissionError('REVIEW_ASSET_BINDING_MISSING_OR_MISMATCHED')
            corrections=asset.get('source_corrections',{})
            if corrections and observation.get('source_correction_ids')!=sorted(corrections):
                raise PermissionError('REVIEW_SOURCE_CORRECTION_SCOPE_MISSING_OR_MISMATCHED')
            triggers=asset.get('context_review_triggers',{})
            if triggers and observation.get('context_trigger_ids')!=sorted(triggers):
                raise PermissionError('REVIEW_CONTEXT_TRIGGER_SCOPE_MISMATCH')
            answer=mais_review(deepcopy(observation))
            if not isinstance(answer,dict) or answer.get('production_authority') is not False:raise PermissionError('MAIS_REVIEW_AUTHORITY_MUST_REMAIN_BOUNDED')
            for correction in corrections.values():
                correction['state']='REVIEW_RECORDED_NOT_SOURCE_TRUTH_APPROVAL'
                correction['review_event_id']=event['id']
            for trigger in triggers.values():
                trigger['state']='CONTEXT_REVIEW_RECORDED_NOT_TRUTH_OR_LEGAL_APPROVAL'
                trigger['review_event_id']=event['id']
            asset['review']=dict(observation_sha256=stable(observation),asset_binding=expected_binding,asset_sha256=stable({k:v for k,v in asset.items() if k not in ('review','human_decision','preparation')}),result=answer)
            asset['human_decision']=None;decision='MAIS_REVIEW_RECORDED'
        elif op=='RECORD_HUMAN_DECISION':
            if not asset['review']:raise ValueError('Prior actual MAIS review required')
            if event.get('review_sha256')!=stable(asset['review']):raise PermissionError('Approval must bind to exact review')
            if event.get('decision') not in ('APPROVE_PREPARATION','REJECT','REQUEST_CHANGES'):raise ValueError('Explicit human decision required')
            asset['human_decision']=dict(actor=event['actor'],decision=event['decision'],review_sha256=event['review_sha256'])
            decision='HUMAN_DECISION_RECORDED'
        elif op=='PREPARE_RELEASE':
            reasons=[]
            if asset['withdrawn']:reasons.append('WITHDRAWN')
            if any(x['state']=='RECEIVED_REVIEW_REQUIRED' for x in asset.get('source_corrections',{}).values()):reasons.append('SOURCE_CORRECTION_NOT_REVIEWED')
            if any(x['state']=='RECEIVED_CONTEXT_REVIEW_REQUIRED' for x in asset.get('context_review_triggers',{}).values()):reasons.append('CONTEXT_TRIGGER_NOT_REVIEWED')
            if asset['classification']!='PUBLIC_CANDIDATE':reasons.append('NONPUBLIC_CLASSIFICATION')
            if asset.get('rights_state')!='APPROVED_PUBLIC':reasons.append('RIGHTS_NOT_APPROVED')
            if asset.get('consent_required') is not False and asset.get('consent_state')!='RECORDED_FOR_THIS_USE':reasons.append('CONSENT_SCOPE_UNPROVEN')
            if not asset['review'] or asset['review']['result'].get('decision')!='ACCEPT_FOR_SHADOW':reasons.append('MAIS_REVIEW_NOT_ACCEPTED')
            if asset['review'] and asset['review']['asset_sha256']!=stable({k:v for k,v in asset.items() if k not in ('review','human_decision','preparation')}):reasons.append('ASSET_CHANGED_SINCE_REVIEW')
            approval=asset['human_decision']
            if not approval or approval['decision']!='APPROVE_PREPARATION' or approval['review_sha256']!=stable(asset['review']):reasons.append('HUMAN_PREPARATION_APPROVAL_MISSING')
            decision='BLOCK_PREPARATION' if reasons else 'READY_FOR_SEPARATE_PUBLICATION_AUTHORIZATION'
            # Preparation is never publication; institutions, signatures, credentials and live execution remain separate gates.
            asset['preparation']=dict(decision=decision,reasons=reasons,publication_executed=False)
    out['events'][event['id']]=fingerprint
    receipt=dict(event_id=event['id'],event_sha256=fingerprint,asset_id=aid,operation=op,decision=decision,
                 agents=route(op),production_authority=False,publication_executed=False)
    out['receipts'].append(receipt)
    assert state==original
    return out,receipt

def route(operation):
    # Routing declarations from the package, not seven trained model agents.
    return {'SUBMIT_CONTEXT_REVIEW_TRIGGER':['AGENT-01-ANI','AGENT-02-ANT','AGENT-06-AEE'],'SUBMIT_SOURCE_CORRECTION':['AGENT-01-ANI','AGENT-02-ANT','AGENT-06-AEE'],'REGISTER_ASSET':['AGENT-01-ANI','AGENT-05-ACC','AGENT-06-AEE'],
            'SUBMIT_REVIEW':['AGENT-02-ANT','AGENT-03-ACF','AGENT-04-ACE','AGENT-06-AEE','AGENT-07-AOS'],
            'RECORD_HUMAN_DECISION':['AGENT-01-ANI','AGENT-06-AEE'],
            'PREPARE_RELEASE':['AGENT-05-ACC','AGENT-07-AOS'],
            'WITHDRAW':['AGENT-06-AEE','AGENT-07-AOS']}[operation]
