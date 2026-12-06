from __future__ import annotations
import json, urllib.request
from urllib.parse import urlparse

ALLOWED_HOSTS={
 'api.ipma.pt',
 'ogcapi.lneg.pt',
 'stac.dataspace.copernicus.eu',
 'geocatalogo.icnf.pt'
}

def get(url, *, accept='application/json', max_bytes=2000000, timeout=20):
    u=urlparse(url)
    if u.scheme!='https' or u.hostname not in ALLOWED_HOSTS:
        raise ValueError('host not allowed')
    req=urllib.request.Request(url,headers={'User-Agent':'MILK-MAIS-V10/1.0','Accept':accept})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        raw=r.read(max_bytes)
        return {
          'url':url,
          'status':getattr(r,'status',200),
          'content_type':r.headers.get('Content-Type',''),
          'bytes':len(raw),
          'raw':raw
        }

def get_json(url, **kw):
    x=get(url,accept='application/json',**kw)
    x['json']=json.loads(x['raw'].decode('utf-8'))
    del x['raw']
    return x
