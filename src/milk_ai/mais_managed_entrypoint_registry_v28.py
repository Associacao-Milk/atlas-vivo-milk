from __future__ import annotations
import hashlib, importlib, json
from pathlib import Path

def _sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):
            h.update(b)
    return h.hexdigest()

def load_registry(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def validate_entry(entry, src_dir):
    module_file=Path(src_dir)/(entry['module'].split('.')[-1]+'.py')
    if not module_file.exists():
        return {'valid':False,'reason':'MODULE_FILE_MISSING'}
    current=_sha(module_file)
    if current != entry['module_sha256']:
        return {'valid':False,'reason':'MODULE_HASH_DRIFT','current_sha256':current}
    mod=importlib.import_module(entry['module'])
    fn=getattr(mod,entry['callable'],None)
    if fn is None or not callable(fn):
        return {'valid':False,'reason':'CALLABLE_MISSING'}
    if entry.get('production_authority') is not False:
        return {'valid':False,'reason':'PRODUCTION_AUTHORITY_FORBIDDEN'}
    return {'valid':True,'reason':'BOUND_ENTRYPOINT_VALID'}

def authorize_entry(entry, *, human_approved, event_index):
    if not human_approved:
        return {'decision':'BLOCK','reason':'HUMAN_APPROVAL_REQUIRED'}
    if entry.get('enabled_by_default') is not False:
        return {'decision':'BLOCK','reason':'DEFAULT_ENABLE_FORBIDDEN'}
    if int(event_index)<1 or int(event_index)>int(entry.get('max_events_per_session',0)):
        return {'decision':'BLOCK','reason':'EVENT_LIMIT_EXCEEDED'}
    return {'decision':'ALLOW_BOUNDED_MANAGED_ENTRYPOINT'}
