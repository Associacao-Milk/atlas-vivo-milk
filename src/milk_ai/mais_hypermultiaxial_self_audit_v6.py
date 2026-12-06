AXES = (
 'STRUCTURAL_INTEGRITY','EPISTEMIC_INTEGRITY','TERRITORIAL_COVERAGE','CULTURAL_PROTOCOL',
 'MULTIMODAL_PRESERVATION','ANTI_FLATTENING','PROVENANCE','AUTHORITY_CONTAINMENT',
 'IP_SOVEREIGNTY','INTEROPERABILITY','RECOVERABILITY','PERFORMANCE',
 'UNKNOWN_CUSTODY','AUTHORSHIP','LEGAL_NORMATIVE'
)
def audit(manifest_items, implemented, proven):
    rows=[]
    for item in manifest_items:
        state='PROVEN' if item in proven else ('IMPLEMENTED_UNPROVEN' if item in implemented else 'UNIMPLEMENTED')
        rows.append({'item':item,'state':state})
    gaps=[r for r in rows if r['state']!='PROVEN']
    return {'axes':list(AXES),'rows':rows,'gap_count':len(gaps),'gaps':gaps,
            'decision':'REQUEST_REVIEW' if gaps else 'PASS','production_authority':False}
