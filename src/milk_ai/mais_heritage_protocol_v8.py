from __future__ import annotations

def evaluate(meta: dict, action: str) -> dict:
    req=[]
    if meta.get('intangible_heritage'):
        if not meta.get('community_context'):
            req.append('COMMUNITY_CONTEXT_REQUIRED')
        if not meta.get('transmission_lineage'):
            req.append('TRANSMISSION_LINEAGE_REQUIRED')
    if action in {'EXPORT','COMMERCIALIZE','TRAIN'}:
        if meta.get('requires_consent') and not meta.get('consent_present'):
            req.append('CONSENT_REQUIRED')
    if action=='TRAIN' and meta.get('may_train') is False:
        req.append('TRAINING_FORBIDDEN')
    if action=='EXPORT' and meta.get('may_export') is False:
        req.append('EXPORT_FORBIDDEN')
    return {
      'decision':'ALLOW' if not req else 'REQUEST_REVIEW',
      'requirements':req,
      'representation_not_replacement':True,
      'authority':'NONE'
    }
