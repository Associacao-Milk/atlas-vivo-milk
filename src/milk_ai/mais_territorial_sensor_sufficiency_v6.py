MANDATORY = {
 'ADMINISTRATIVE','DEMOGRAPHIC','LAND_USE','TOPOGRAPHY','GEOLOGY','HYDROLOGY',
 'METEOROLOGY','BIODIVERSITY','CULTURAL_HERITAGE','INTANGIBLE_HERITAGE',
 'HISTORICAL_CHANGE','LEGAL','COMMUNITY_STEWARDSHIP','PROVENANCE'
}
def assess(available, required=None):
    req=set(required or MANDATORY); have=set(available)
    missing=sorted(req-have)
    coverage=(len(req)-len(missing))/len(req) if req else 1.0
    return {'required':sorted(req),'available':sorted(have & req),'missing':missing,'coverage':coverage,
            'decision':'SUFFICIENT' if not missing else 'REQUEST_REVIEW',
            'message':'TERRITORIAL_SENSOR_OK' if not missing else 'IDENTIFY_INSUFFICIENT_TERRITORIAL_SENSOR',
            'authority':'NONE'}
