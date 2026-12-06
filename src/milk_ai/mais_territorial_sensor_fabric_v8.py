from __future__ import annotations

DOMAIN_TO_SOURCES={
 'ADMINISTRATIVE':['DGT_OGC_API','SNIG_RNDG'],
 'DEMOGRAPHIC':['INE'],
 'LAND_USE':['DGT_OGC_API','SNIG_RNDG','COPERNICUS_STAC'],
 'TOPOGRAPHY':['DGT_OGC_API','SNIG_RNDG'],
 'GEOLOGY':['LNEG_GEOSPATIAL'],
 'HYDROGEOLOGY':['LNEG_GEOSPATIAL','APA_SNIRH'],
 'HYDROLOGY':['APA_SNIRH'],
 'METEOROLOGY':['IPMA_API'],
 'CLIMATE':['IPMA_API','COPERNICUS_STAC'],
 'SEISMIC':['IPMA_API'],
 'BIODIVERSITY':['ICNF'],
 'FORESTRY':['ICNF'],
 'PROTECTED_AREAS':['ICNF'],
 'EARTH_OBSERVATION':['COPERNICUS_STAC'],
 'INTANGIBLE_HERITAGE':['UNESCO_ICH','DIARIO_REPUBLICA'],
 'HERITAGE_COMMUNITY':['COE_FARO','EUR_LEX'],
 'LEGAL':['DIARIO_REPUBLICA','EUR_LEX'],
}

class TerritorialSensorFabric:
    def plan(self, required_domains):
        required=sorted(set(required_domains))
        mapping={}
        missing=[]
        for d in required:
            src=DOMAIN_TO_SOURCES.get(d,[])
            mapping[d]=src
            if not src:
                missing.append(d)
        return {
          'required_domains':required,
          'source_plan':mapping,
          'unmapped_domains':missing,
          'decision':'PLAN_READY' if not missing else 'REQUEST_REVIEW',
          'network_action_performed':False,
          'autonomous_fetch':False
        }

    def ingest_local(self, *, source_id, domain, features, provenance):
        if not isinstance(features,list):
            raise TypeError('features must be list')
        return {
          'source_id':source_id,
          'domain':domain,
          'feature_count':len(features),
          'provenance':provenance,
          'status':'OBSERVED_LOCAL',
          'production_authority':False
        }
