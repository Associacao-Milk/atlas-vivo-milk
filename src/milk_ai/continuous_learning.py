"""Additive private episodic memory and evidence-bound evaluation for MILK.

This records continuous experiential learning without altering model weights,
existing motors or their ownership. Full JSON contexts and disagreements survive.
Media remain original local assets with explicit references; no remote fetching,
identity inference, decoding, executable source ingestion or background jobs.
Hash chains detect changes relative to a retained checkpoint, not a malicious
rewrite of both ledger and its anchor. Use sovereign backups and access control.
"""
from copy import deepcopy
from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib, json, sqlite3, threading
from pathlib import Path

SCHEMA='milk.continuous_learning.evidence_bound.v1'

def canonical(value):
    """Serialize explicit JSON records without truncation, NaN or key coercion."""
    def check(x):
        if isinstance(x,dict):
            if any(not isinstance(k,str) for k in x):raise TypeError('STRING_JSON_KEYS_REQUIRED')
            for v in x.values():check(v)
        elif isinstance(x,list):
            for v in x:check(v)
        elif x is not None and type(x) not in (str,int,float,bool):raise TypeError('EXPLICIT_JSON_OR_TYPED_MEDIA_REFERENCE_REQUIRED')
    check(value)
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def sha(value):return hashlib.sha256(canonical(value).encode('utf8')).hexdigest()

def checked_path(path,root):
    """Constrain ledger creation and local media reads to an explicit approved root."""
    root=Path(root).absolute();p=Path(path).absolute()
    if not p.is_relative_to(root):raise ValueError('PATH_OUTSIDE_APPROVED_ROOT')
    for a in [p,*p.parents,root]:
        if a.is_symlink() or getattr(a,'is_junction',lambda:False)():raise ValueError('LINKED_PATH_NOT_ALLOWED')
    if not p.resolve(strict=False).is_relative_to(root.resolve(strict=False)):raise ValueError('RESOLVED_PATH_OUTSIDE_ROOT')
    return p

def is_sha(value):return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)

class ContinuousLearningLedger:
    """Durable episodes, independent review envelopes and recoverable curricula.

The evaluation verifier is trusted installed code supplied by native governance;
no Boolean supplied inside an episode grants evaluation authority. Its declared
authority must be checked by that native implementation, not by name matching.
"""
    def __init__(self,*,path,approved_root,evaluation_verifier):
        if not callable(evaluation_verifier):raise TypeError('TRUSTED_NATIVE_EVALUATION_VERIFIER_REQUIRED')
        self.path=checked_path(path,approved_root);self.root=Path(approved_root).absolute()
        if not self.root.is_dir() or not self.path.parent.is_dir():raise ValueError('EXISTING_APPROVED_STORAGE_DIRECTORY_REQUIRED')
        self.evaluation_verifier=evaluation_verifier;self._lock=threading.RLock()
        for suffix in ('-wal','-shm','-journal'):
            q=checked_path(str(self.path)+suffix,self.root)
            if q.exists():raise ValueError('ACTIVE_OR_RECOVERABLE_SQLITE_SIDECAR_REQUIRES_RECONCILIATION')
        if self.path.exists():
            with self._connect() as c:
                actual=c.execute("SELECT value FROM metadata WHERE key='schema'").fetchone()
                if actual!=(SCHEMA,):raise ValueError('EXISTING_DATABASE_NOT_A_MILK_LEARNING_LEDGER')
        else:
            # Exclusive create avoids replacing an existing unrelated database.
            with self.path.open('xb'):pass
            with self._connect() as c:
                c.execute('CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
                c.execute('INSERT INTO metadata VALUES(?,?)',('schema',SCHEMA))
                c.execute('CREATE TABLE events(sequence INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,previous_sha256 TEXT NOT NULL,payload_json TEXT NOT NULL,event_sha256 TEXT UNIQUE NOT NULL,recorded_utc TEXT NOT NULL)')
        self.verify()
    @contextmanager
    def _connect(self):
        checked_path(self.path,self.root)
        c=sqlite3.connect(str(self.path),timeout=10);c.execute('PRAGMA busy_timeout=10000');c.execute('PRAGMA synchronous=FULL')
        if c.execute('PRAGMA journal_mode').fetchone()[0].lower()!='delete':
            c.close();raise ValueError('UNEXPECTED_LEDGER_JOURNAL_MODE')
        try:
            with c:yield c
        finally:c.close()
    def _verify_connection(self,c):
        previous='0'*64;sequence=0
        if c.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:raise ValueError('LEDGER_SQLITE_INTEGRITY_FAILURE')
        for seq,eid,prev,payload,h,at in c.execute('SELECT * FROM events ORDER BY sequence'):
            if seq!=sequence+1 or prev!=previous or sha({'sequence':seq,'event_id':eid,'previous_sha256':prev,'payload_json':payload,'recorded_utc':at})!=h:
                raise ValueError('LEDGER_CHAIN_INTEGRITY_FAILURE')
            if canonical(json.loads(payload))!=payload:raise ValueError('NONCANONICAL_EVENT')
            sequence=seq;previous=h
        return {'events':sequence,'head_sha256':previous,'scope':'LOCAL_HASH_CHAIN_NOT_EXTERNAL_AUTHORITY_OR_RETENTION_GUARANTEE'}
    def verify(self,*,expected_checkpoint=None):
        """Verify every event and optionally an independently retained prior anchor."""
        with self._lock,self._connect() as c:
            result=self._verify_connection(c)
            if expected_checkpoint is not None:
                count=expected_checkpoint['events'];head=expected_checkpoint['head_sha256']
                row=c.execute('SELECT event_sha256 FROM events WHERE sequence=?',(count,)).fetchone() if count else ('0'*64,)
                if result['events']<count or row!=(head,):raise ValueError('RETAINED_CHECKPOINT_MISMATCH')
            return result
    def append(self,record):
        """Persist the complete event atomically; no deletion or overwriting API."""
        payload=canonical(deepcopy(record));event_id=hashlib.sha256(payload.encode('utf8')).hexdigest()
        with self._lock,self._connect() as c:
            c.execute('BEGIN IMMEDIATE')
            head=self._verify_connection(c)
            prior=c.execute('SELECT event_sha256 FROM events WHERE event_id=?',(event_id,)).fetchone()
            if prior:return {'event_sha256':prior[0],'idempotent_existing':True}
            seq=head['events']+1;at=datetime.now(timezone.utc).isoformat()
            envelope={'sequence':seq,'event_id':event_id,'previous_sha256':head['head_sha256'],'payload_json':payload,'recorded_utc':at};h=sha(envelope)
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(seq,event_id,head['head_sha256'],payload,h,at))
            return {'event_sha256':h,'sequence':seq,'idempotent_existing':False}
    def __call__(self,record):return self.append(record)
    def events(self):
        """Return all original events in order; no context abridgement."""
        with self._lock,self._connect() as c:
            self._verify_connection(c)
            return [{'sequence':seq,'event_sha256':h,'original':json.loads(payload)} for seq,h,payload in c.execute('SELECT sequence,event_sha256,payload_json FROM events ORDER BY sequence')]
    def observe(self,*,capability,inputs_original,outputs_original,context_original,media_references,expression_state):
        """Bind experience to an exact source version and retain all modality fields."""
        if not isinstance(capability,dict) or not is_sha(capability.get('source_sha256')) or not capability.get('qualified_name') or not capability.get('module'):
            raise ValueError('HASH_BOUND_CAPABILITY_REFERENCE_REQUIRED')
        if not isinstance(media_references,list) or not isinstance(expression_state,str):raise TypeError('EXPLICIT_MEDIA_AND_EXPRESSION_FIELDS_REQUIRED')
        return self.append({'event':'CAPABILITY_OBSERVATION','schema':SCHEMA,'capability':deepcopy(capability),
            'inputs_original':deepcopy(inputs_original),'outputs_original':deepcopy(outputs_original),'context_original':deepcopy(context_original),
            'media_references_original':deepcopy(media_references),'expression_state_literal':expression_state,
            'silence_is_legitimate':expression_state=='SILENCE','silence_meaning_inferred':False,'weights_changed':False})
    def assess_media(self,reference,*,approved_media_roots):
        """Check original bytes and ranges, not their meaning or rights licence."""
        original=deepcopy(reference);issues=[];h=None
        if not isinstance(reference,dict):return {'original_reference':original,'issues':['MEDIA_REFERENCE_SCHEMA'],'discarded':False,'byte_integrity_verified':False}
        if not isinstance(reference.get('path'),str):
            return {'original_reference':original,'issues':['EXPLICIT_LOCAL_MEDIA_PATH_REQUIRED'],'discarded':False,'byte_integrity_verified':False}
        p=Path(reference['path'])
        try:
            roots=[Path(x).absolute() for x in approved_media_roots]
            root=next((r for r in roots if p.absolute().is_relative_to(r)),None)
            if root is None:raise ValueError('MEDIA_OUTSIDE_APPROVED_ROOTS')
            p=checked_path(p,root)
            if not p.is_file():raise ValueError('MEDIA_TO_RECOVER')
            media_digest=hashlib.sha256()
            with p.open('rb') as f:
                for b in iter(lambda:f.read(1024*1024),b''):media_digest.update(b)
            h=media_digest.hexdigest()
            if not is_sha(reference.get('sha256')) or h!=reference['sha256']:issues.append('MEDIA_HASH_MISMATCH')
        except (ValueError,OSError) as e:issues.append(str(e))
        return {'original_reference':original,'observed_sha256':h,'issues':issues,'discarded':False,
            'byte_integrity_verified':not issues,'decoded_or_semantically_understood':False,'licence_or_consent_inferred':False}
    def evaluate(self,observation_hash,*,rubric_original,dimensions_original,native_evaluator_receipt):
        """Record multidimensional independent checks and retain disagreements.

        Explicit SILENCE may be tested for correct preservation, never interpreted
        or penalized as failure to speak. No global score hides failed dimensions.
        """
        event=next((e for e in self.events() if e['event_sha256']==observation_hash),None)
        if event is None or event['original'].get('event')!='CAPABILITY_OBSERVATION':raise ValueError('EXACT_OBSERVATION_REQUIRED')
        if not isinstance(dimensions_original,list) or not dimensions_original:raise ValueError('NONEMPTY_EXPLICIT_EVALUATION_DIMENSIONS_REQUIRED')
        seen=set()
        for d in dimensions_original:
            if not isinstance(d,dict) or not d.get('criterion_id') or d.get('state') not in ('PASS','FAIL','UNASSESSED','DISAGREEMENT'):raise ValueError('EXPLICIT_DIMENSION_STATE_REQUIRED')
            if d['criterion_id'] in seen:raise ValueError('DUPLICATE_EVALUATION_DIMENSION_REQUIRES_RECONCILIATION')
            seen.add(d['criterion_id'])
            if event['original']['silence_is_legitimate'] and d.get('criterion_id') in ('must_speak','absence_of_speech','silence_as_missing_evidence'):
                raise ValueError('SILENCE_IS_LEGITIMATE_NOT_A_DEFICIT_METRIC')
        request={'observation_sha256':observation_hash,'capability':event['original']['capability'],'rubric_original':deepcopy(rubric_original),
            'dimensions_original':deepcopy(dimensions_original),'native_evaluator_receipt':deepcopy(native_evaluator_receipt)}
        reply=self.evaluation_verifier(deepcopy(request))
        if not isinstance(reply,dict) or reply.get('verified') is not True or reply.get('evaluation_request_sha256')!=sha(request):
            return self.append({'event':'EVALUATION_RETAINED_REQUIRES_NATIVE_REVIEW','request_original':request,'verification_original':deepcopy(reply),'discarded':False})
        return self.append({'event':'CAPABILITY_EVALUATED','request_original':request,'native_verification':deepcopy(reply),
            'all_declared_dimensions_pass':all(d['state']=='PASS' for d in dimensions_original),'global_intelligence_certified':False,'subjective_consciousness_certified':False})
    def withdraw_learning_use(self,observation_hash,*,decision_original):
        """Record withdrawal without promoting deletion or erasing historical context.

        Legal erasure and protected custody require the sovereign retention policy;
        this method changes future curriculum eligibility only.
        """
        if not any(e['event_sha256']==observation_hash and e['original'].get('event')=='CAPABILITY_OBSERVATION' for e in self.events()):raise ValueError('OBSERVATION_NOT_FOUND')
        return self.append({'event':'LEARNING_USE_WITHDRAWN','observation_sha256':observation_hash,'decision_original':deepcopy(decision_original),'historical_record_erased':False})
    def curriculum(self):
        """Reconstruct eligible experiences and correction tasks with full context.

        Eligibility requires all explicit checks passing in the latest verified
        evaluation and no withdrawal. It is not a training launch or approval of
        community rights. Failed, disputed and unknown episodes remain available.
        """
        events=self.events();obs={};latest={};withdrawn=set()
        for e in events:
            r=e['original'];kind=r.get('event')
            if kind=='CAPABILITY_OBSERVATION':obs[e['event_sha256']]=e
            elif kind in ('CAPABILITY_EVALUATED','EVALUATION_RETAINED_REQUIRES_NATIVE_REVIEW'):latest[r['request_original']['observation_sha256']]=e
            elif kind=='LEARNING_USE_WITHDRAWN':withdrawn.add(r['observation_sha256'])
        rows=[]
        for h,o in obs.items():
            ev=latest.get(h);verified=False
            if ev and ev['original'].get('event')=='CAPABILITY_EVALUATED':
                request=ev['original']['request_original'];reply=self.evaluation_verifier(deepcopy(request))
                verified=isinstance(reply,dict) and reply.get('verified') is True and reply.get('evaluation_request_sha256')==sha(request)
            eligible=bool(verified and ev['original'].get('all_declared_dimensions_pass') is True and all(d['state']=='PASS' for d in ev['original']['request_original']['dimensions_original']) and h not in withdrawn)
            rows.append({'observation_sha256':h,'observation_complete':o['original'],'latest_verified_evaluation_complete':ev['original'] if ev else None,
                'eligible_as_reviewed_learning_example':eligible,'learning_use_withdrawn':h in withdrawn,
                'correction_or_investigation_required':not eligible and h not in withdrawn,'discarded':False,'weights_changed':False})
        return {'schema':SCHEMA,'episodes':rows,'whole_architecture_training_certified':False,'automatic_weight_updates':False,'checkpoint':self.verify()}
