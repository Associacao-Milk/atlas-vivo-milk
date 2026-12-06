from __future__ import annotations
import json, urllib.request
from urllib.parse import urlparse

BASE='https://ogcapi.dgterritorio.gov.pt/'
ALLOWED_HOST='ogcapi.dgterritorio.gov.pt'

def _get_json(url, timeout=20):
    u=urlparse(url)
    if u.scheme!='https' or u.hostname!=ALLOWED_HOST:
        raise ValueError('DGT connector host not allowed')
    req=urllib.request.Request(url,headers={'User-Agent':'MILK-MAIS-V9/1.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as r:
        raw=r.read(2_000_000)
        ctype=(r.headers.get('Content-Type') or '').lower()
        if 'json' not in ctype:
            raise ValueError('Expected JSON response')
        return json.loads(raw.decode('utf-8'))

def collections():
    return _get_json(BASE.rstrip('/')+'/collections')

def discover_targets():
    obj=collections()
    rows=obj.get('collections',[])
    out=[]
    for r in rows:
        title=str(r.get('title') or '')
        rid=str(r.get('id') or '')
        hay=(title+' '+rid).lower()
        if 'caop' in hay or 'carta administrativa oficial' in hay:
            out.append({'kind':'CAOP','id':rid,'title':title})
        if 'cos' in hay or 'ocupação do solo' in hay or 'ocupacao do solo' in hay:
            out.append({'kind':'COS','id':rid,'title':title})
    return out

def sample_items(collection_id, limit=2):
    q='?limit='+str(max(1,min(int(limit),5)))
    return _get_json(BASE.rstrip('/')+'/collections/'+collection_id+'/items'+q)
