from __future__ import annotations

AXES=(
 'SOURCE_REGISTRY','PROVENANCE','ANTI_FLATTENING','HERITAGE_PROTOCOL',
 'TERRITORIAL_SENSOR_FABRIC','MILK_DELIBERATION_BRIDGE','IP_SOVEREIGNTY',
 'LEGAL_NORMATIVE','INTEROPERABILITY','DOCUMENTATION','MANIFEST_SYNC'
)

def audit(status: dict):
    rows=[{'axis':a,'ok':bool(status.get(a,False))} for a in AXES]
    gaps=[r['axis'] for r in rows if not r['ok']]
    return {
      'rows':rows,
      'gaps':gaps,
      'decision':'PASS' if not gaps else 'REQUEST_REVIEW',
      'production_authority':False
    }
