from __future__ import annotations

REQUIRED={
 'IPMA_WARNINGS':('METEOROLOGY','IPMA'),
 'IPMA_SEISMIC_CONTINENT_MADEIRA':('SEISMIC','IPMA'),
 'LNEG_OGC_API':('GEOLOGY','LNEG'),
 'COPERNICUS_STAC_COLLECTIONS':('EARTH_OBSERVATION','COPERNICUS'),
 'ICNF_GEOCATALOG':('BIODIVERSITY','ICNF')
}

def review(source_id, status, provenance_ok):
    reasons=[]
    if source_id not in REQUIRED:
        reasons.append('UNDECLARED_SOURCE')
    if int(status) != 200:
        reasons.append('SOURCE_NOT_OK')
    if not provenance_ok:
        reasons.append('PROVENANCE_REQUIRED')
    return {
      'decision':'ACCEPT_FOR_SHADOW' if not reasons else 'REQUEST_REVIEW',
      'reasons':reasons,
      'source_id':source_id,
      'domain':REQUIRED.get(source_id,(None,None))[0],
      'authority':REQUIRED.get(source_id,(None,None))[1],
      'production_authority':False
    }
