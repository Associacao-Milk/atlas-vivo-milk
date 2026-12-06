from __future__ import annotations
from milk_ai.mais_http_readonly_connector_v10 import get_json, get

SOURCES={
 'IPMA_WARNINGS':'https://api.ipma.pt/open-data/forecast/warnings/warnings_www.json',
 'IPMA_SEISMIC_CONTINENT_MADEIRA':'https://api.ipma.pt/open-data/observation/seismic/7.json',
 'LNEG_OGC_API':'https://ogcapi.lneg.pt/',
 'COPERNICUS_STAC_COLLECTIONS':'https://stac.dataspace.copernicus.eu/v1/collections',
 'ICNF_GEOCATALOG':'https://geocatalogo.icnf.pt/catalogo_tema1.html'
}

def fetch(source_id):
    url=SOURCES[source_id]
    if source_id=='ICNF_GEOCATALOG':
        x=get(url,accept='text/html')
        return {'source_id':source_id,'url':url,'status':x['status'],'content_type':x['content_type'],'bytes':x['bytes']}
    x=get_json(url)
    return {'source_id':source_id,'url':url,'status':x['status'],'content_type':x['content_type'],'bytes':x['bytes'],'json':x['json']}
