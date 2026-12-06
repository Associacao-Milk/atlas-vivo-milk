from __future__ import annotations

def review(*, source_kind, collection_id, item_count, provenance_ok, license_id):
    reasons=[]
    if source_kind not in {'CAOP','COS'}:
        reasons.append('UNEXPECTED_SOURCE_KIND')
    if not collection_id:
        reasons.append('MISSING_COLLECTION_ID')
    if item_count < 1:
        reasons.append('EMPTY_SAMPLE')
    if not provenance_ok:
        reasons.append('PROVENANCE_REQUIRED')
    if not license_id:
        reasons.append('LICENSE_REQUIRED')
    return {
      'decision':'ACCEPT_FOR_SHADOW' if not reasons else 'REQUEST_REVIEW',
      'reasons':reasons,
      'source_kind':source_kind,
      'collection_id':collection_id,
      'item_count':item_count,
      'production_authority':False,
      'training_authority':False,
      'graph_mutation_authority':False
    }
