"""Compose authorial domain contracts, native MAIS review and transversal ductility.

No contract satisfaction is a production permission. Existing native gates remain
caller-bound, so integration cannot silently replace the installed architecture.
"""
from copy import deepcopy
from . import domains as domains
from . import ductility as ductility

def evaluate_request(*,domain_records,query,query_embedding,graph_gateway,policy,metrics,
                     native_mais_review,observation,target='MILK',native_unknown_preserve=None):
    original=deepcopy(domain_records)
    assessments={name:domains.inspect(name,domain_records[name]) if name in domain_records else
                 dict(domain=name,decision='REVIEW',issues=['DOMAIN_UNOBSERVED_RETAIN_IN_CUSTODY']) for name in domains.DOMAINS}
    unknown_custody={}
    for name,record in original.items():
        if name in domains.DOMAINS:continue
        assessments[name]=dict(domain=name,decision='REVIEW',issues=['NEW_DOMAIN_RETAINED_FOR_RESEARCH'],original_preserved=deepcopy(record))
        fallback=dict(term=name,context=deepcopy(record),state='UNKNOWN_RECEIVED',native_custody_callback=False)
        if native_unknown_preserve:
            try:
                retained=native_unknown_preserve(name,deepcopy(record))
            except Exception:
                retained=None
                assessments[name]['issues'].append('NATIVE_UNKNOWN_CUSTODY_CALLBACK_FAILED')
            if isinstance(retained,dict) and retained.get('term')==name and isinstance(retained.get('state'),str) and retained['state'].startswith('UNKNOWN_'):
                custody=deepcopy(retained)
                custody['native_custody_callback']=True
            else:
                custody=fallback
                custody['state']='UNKNOWN_PRESERVATION_REQUIRES_REVIEW'
                assessments[name]['issues'].append('NATIVE_UNKNOWN_CUSTODY_INVALID')
        else:
            custody=fallback
        custody['original_record']=deepcopy(record)
        unknown_custody[name]=custody
    native=native_mais_review(deepcopy(observation))
    if native.get('production_authority') is not False:raise PermissionError('Native review cannot grant production authority')
    decision=ductility.DuctilityController().evaluate(query,query_embedding,graph_gateway,policy,metrics,target=target)
    pending=[name for name,a in assessments.items() if a['decision']!='CONTRACT_STRUCTURALLY_SATISFIED']
    ready=not pending and native.get('decision')=='ACCEPT_FOR_SHADOW' and decision.state=='GREEN'
    assert domain_records==original
    return dict(status='READY_FOR_HUMAN_REVIEW' if ready else 'CONTINUE_RESEARCH_AND_REVIEW',
        domain_assessments=assessments,native_mais_review=native,ductility=decision.telemetry,
        atlas_uniforms=ductility.atlas_uniforms(decision),selected_source_ids=[c.source_id for c in decision.selected],
        deferred_candidate_ids=list(decision.deferred_ids),pending_domains=pending,
        query_preserved=query,unknown_need_discarded=False,domain_records_preserved=True,
        original_domain_records=original,unknown_domain_custody=unknown_custody,
        production_authority=False,publication_executed=False,model_generation_executed=False,
        contract_evidence_truth_verified=False,installed=False,
        market_scope='Candidate composition for verifiable governance, contextual preservation and interoperability; no certification or revenue guarantee')
