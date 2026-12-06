
"""MILK private, managed advisory evidence lookup. No production or training authority."""
import contextlib,hashlib,importlib.util,json,pathlib,re,sqlite3,sys
from .runtime_paths import CANONICAL_ROOT as ROOT
from .mais_managed_entrypoint_registry_v28 import authorize_entry,validate_entry
from .global_non_regression_gate_v1 import baseline_snapshot
from .hypergraph import SovereignHypergraph
from .relational_hypergraph_bridge import add_evidence_node
from .memory_firewall_v1 import classify_memory,can_transition
from .metacognition_transversal import evaluate as reflect
DATA=ROOT/'data/mais_managed_entrypoints_v28/OBSERVATORY_PRIVATE_EVIDENCE_V1'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ident(p):
    s=p.stat();return [s.st_size,s.st_mtime_ns,s.st_ino]
def verify():
    lock=json.loads((DATA/'DEPENDENCY_LOCK.json').read_text(encoding='utf8'))
    if baseline_snapshot()['core_sha256']!=lock['core_sha256']:raise ValueError('CORE_DRIFT')
    for k,v in lock['sha256'].items():
        if sha(pathlib.Path(k))!=v:raise ValueError('DEPENDENCY_DRIFT')
    for k,v in lock['file_identity'].items():
        if ident(pathlib.Path(k))!=v:raise ValueError('SOURCE_IDENTITY_DRIFT')
    return lock
def decode(v):
    if not isinstance(v,str) or not re.fullmatch('[a-fA-F0-9]{64}',v):raise ValueError('INVALID_HASH')
    return bytes.fromhex(v)
def invoke(request,*,human_approved=False,event_index=1):
    if type(event_index) is not int:return {'decision':'BLOCK','reason':'INVALID_EVENT_INDEX'}
    entry=json.loads((DATA/'MANAGED_ENTRYPOINT.json').read_text(encoding='utf8'))
    a=authorize_entry(entry,human_approved=human_approved is True,event_index=event_index)
    if a['decision']!='ALLOW_BOUNDED_MANAGED_ENTRYPOINT':return a
    if not isinstance(request,dict) or not set(request)<={'claim_id','source_sha','path_hash','source_line','after','limit','domain'}:return {'decision':'BLOCK','reason':'INVALID_REQUEST'}
    if request.get('domain','MILK')!='MILK':return {'decision':'BLOCK','reason':'PRIVATE_MILK_ONLY'}
    try:
        if not validate_entry(entry,ROOT/'src/milk_ai')['valid']:raise ValueError('ENTRY_DRIFT')
        lock=verify()
        limit=request.get('limit',32);after=request.get('after',-1)
        if type(limit) is not int or not 1<=limit<=128 or type(after) is not int or after< -1:raise ValueError('INVALID_BOUND')
        if 'claim_id' in request and not {'source_sha','path_hash','source_line'}&request.keys():
            where='claim_id=?';args=[decode(request['claim_id'])]
        elif 'claim_id' not in request and {'source_sha','path_hash','source_line'}<=request.keys() and type(request['source_line']) is int and request['source_line']>0:
            where='source_sha=? AND path_hash=? AND source_line=?';args=[decode(request['source_sha']),decode(request['path_hash']),request['source_line']]
        else:raise ValueError('INVALID_QUERY')
        # Load the qualified local reader only after its source and dependencies are verified.
        lp=pathlib.Path(lock['locator']);spec=importlib.util.spec_from_file_location('_milk_observatory_qualified_locator_v1',lp)
        loc=importlib.util.module_from_spec(spec);spec.loader.exec_module(loc)
        db=pathlib.Path(lock['db']);archive=pathlib.Path(lock['archive'])
        with contextlib.closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=5)) as c:
            c.execute('PRAGMA query_only=ON')
            cp=c.execute('SELECT offset,rows,linked,auto_actions,prefix_sha,status FROM checkpoint').fetchone()
            if cp!=(lock['archive_bytes'],lock['rows'],lock['rows'],0,lock['archive_sha'],'COMPLETE'):raise ValueError('INDEX_CHECKPOINT_DRIFT')
            rows=c.execute('SELECT offset FROM locators WHERE '+where+' AND offset>? ORDER BY offset LIMIT ?',(*args,after,limit+1)).fetchall()
            offsets=[x[0] for x in rows[:limit]]
            hg=SovereignHypergraph();ev=[];ids=[]
            for offset in offsets:
                p=loc.native_pointer(c,archive,offset)
                if not p['localizacao']['source_pair_linked'] or p['localizacao']['automatic_action']:raise ValueError('UNQUALIFIED_OBSERVATION')
                n=add_evidence_node(hg,p)
                if n.type!='EVIDENCE' or n.validation_state!='pending' or n.metadata.get('bridge_policy')!='HASH_AND_POINTER_ONLY_NO_EXCERPT':raise ValueError('NATIVE_CONTRACT_DRIFT')
                ids.append(n.id);ev.append({'source_id':p['fonte_id'],'sha256':p['excerto_hash']})
            state=classify_memory(provenance_present=True,corroborated=False,human_approved=False)
            if state!='ADVISORY' or can_transition(state,'COMMITTED'):raise ValueError('MEMORY_FIREWALL_DRIFT')
            meta=reflect({'request_id':hashlib.sha256(json.dumps(request,sort_keys=True).encode()).hexdigest(),'domain':'MILK','action':'reflect','evidence':ev,'human_review':False})
            if meta['can_execute'] is not False:raise ValueError('METACOGNITION_AUTHORITY_DRIFT')
            return {'decision':'ADVISORY_EVIDENCE_READY','evidence':ev,'native_node_ids':ids,'memory_state':state if ev else 'NO_EVIDENCE','metacognition':meta,'has_more':len(rows)>limit,'continuation':offsets[-1] if len(rows)>limit else None,'truth_validation':'PENDING','production_authority':False,'canonical_graph_writes':0}
    except (OSError,ValueError,RuntimeError,sqlite3.Error,KeyError,ImportError):
        return {'decision':'BLOCK','reason':'INTEGRITY_OR_REQUEST_FAILURE'}
