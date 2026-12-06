"""Historical citations and source-quoted observations, without legal authority.

Capture catalogue is supplied by a trusted local archival workflow, not by the
model or client request. Version observations never classify people, silence,
or the identity of an architecture, and never certify normative applicability.
"""
from copy import deepcopy
from datetime import datetime,timedelta
from hashlib import sha256
import json

def stable(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def aware(value):
    instant=datetime.fromisoformat(value.replace('Z','+00:00')) if isinstance(value,str) else value
    if not isinstance(instant,datetime) or instant.tzinfo is None:raise ValueError('EXPLICIT_AWARE_TIME_REQUIRED')
    return instant

class NormativeReferenceResolver:
    def __init__(self,trusted_captures):
        self._captures=deepcopy(trusted_captures)
        for capture in self._captures.values():
            if sha256(capture['text'].encode()).hexdigest()!=capture['text_sha256']:
                raise ValueError('CAPTURE_TEXT_INTEGRITY_MISMATCH')
            aware(capture['checked_at'])
        self._references={};self._observations={};self._conflicting_inputs=[]

    def _append(self,table,record):
        if not isinstance(record,dict) or not isinstance(record.get('id'),str) or not record['id']:
            raise ValueError('IDENTIFIED_RECORD_REQUIRED')
        kept=deepcopy(record);digest=stable(kept)
        if kept['id'] in table:
            prior=table[kept['id']]
            if stable(prior)==digest:return {'state':'IDEMPOTENT','record_sha256':digest}
            self._conflicting_inputs.append({'existing':deepcopy(prior),'incoming':kept})
            return {'state':'IDENTIFIER_CONFLICT_BOTH_INPUTS_RETAINED','record_sha256':digest}
        table[kept['id']]=kept
        return {'state':'RECORDED_WITH_ORIGINAL_FIELDS','record_sha256':digest}

    def record_reference(self,reference):
        for key in ('canonical_id','literal','cited_version','source_ref'):
            if not isinstance(reference.get(key),str) or not reference[key]:raise ValueError('REFERENCE_FIELD_REQUIRED:'+key)
        return self._append(self._references,reference)

    def record_observation(self,observation):
        if not isinstance(observation,dict):raise ValueError('OBSERVATION_OBJECT_REQUIRED')
        kept=deepcopy(observation);kept['original_observation']=deepcopy(observation);problems=[]
        capture=self._captures.get(kept.get('capture_id'))
        if capture is None:problems.append('NO_TRUSTED_CAPTURE_FOR_THIS_OBSERVATION')
        else:
            if kept.get('source_url')!=capture['source_url']:problems.append('SOURCE_URL_CAPTURE_MISMATCH')
            if kept.get('capture_text_sha256')!=capture['text_sha256']:problems.append('SOURCE_TEXT_CAPTURE_MISMATCH')
            excerpt=kept.get('claim_excerpt')
            if not isinstance(excerpt,str) or not excerpt or excerpt not in capture['text']:
                problems.append('CLAIM_EXCERPT_NOT_IN_CAPTURE')
            elif any(not isinstance(kept.get(key),str) or not kept[key] or kept[key] not in excerpt for key in ('edition_quote','status_quote')):
                problems.append('EDITION_AND_STATUS_NOT_IN_SAME_QUOTED_EXCERPT')
            kept['checked_at']=capture['checked_at']
            kept['raw_capture_sha256']=capture['raw_sha256']
        if not isinstance(kept.get('canonical_id'),str) or not kept['canonical_id']:problems.append('REFERENCE_ID_NOT_ESTABLISHED')
        if not isinstance(kept.get('version_id'),str) or not kept['version_id']:problems.append('EXPLICIT_VERSION_ID_REQUIRED')
        kept['evidence_problems']=problems
        kept['source_quote_verified']=not problems
        kept['interpretation_authority']='ATTRIBUTED_OBSERVATION_NOT_LEGAL_APPLICABILITY_OR_CURRENT_EDITION_CERTIFICATION'
        return self._append(self._observations,kept)

    def resolve(self,reference_id,*,at,max_age):
        at=aware(at)
        if not isinstance(max_age,timedelta) or max_age<=timedelta():raise ValueError('EXPLICIT_POSITIVE_RECHECK_WINDOW_REQUIRED')
        reference=deepcopy(self._references[reference_id])
        observations=[deepcopy(x) for x in self._observations.values() if x.get('canonical_id')==reference['canonical_id']]
        timely=[];stale=[];future=[];unsupported=[]
        for observation in observations:
            if not observation['source_quote_verified']:unsupported.append(observation);continue
            checked=aware(observation['checked_at'])
            if checked>at:future.append(observation)
            elif at-checked>max_age:stale.append(observation)
            else:timely.append(observation)
        versions=sorted({x['version_id'] for x in timely})
        if not timely:state='RECHECK_REQUIRED_NO_TIMELY_SOURCE_QUOTED_OBSERVATION'
        elif len(versions)>1:state='MULTIPLE_OBSERVED_EDITIONS_REVIEW_REQUIRED'
        elif len({x['status_quote'] for x in timely})>1:state='DIFFERENT_SOURCE_STATUS_CLAIMS_REVIEW_REQUIRED'
        else:state='SOURCE_QUOTED_VERSION_STATUS_OBSERVED_AS_OF_CAPTURE'
        return {'state':state,'reference':reference,'observations':observations,'timely_observations':timely,
            'stale_observations':stale,'future_observations':future,'unsupported_observations':unsupported,
            'observed_version_ids':versions,'cited_version_observed_in_window':reference['cited_version'] in versions,
            'checked_as_of':at.isoformat(),'max_age_seconds':max_age.total_seconds(),
            'current_version_verified':False,'normative_applicability_verified':False,
            'legal_certification':False,'production_authority':False,
            'recheck_before_action':True,'original_citation_preserved':True}

    def genealogy(self):
        return deepcopy({'references':self._references,'observations':self._observations,'conflicting_inputs':self._conflicting_inputs})


def load_history(binding_path):
    """Load only pinned local archival evidence; never fetch or execute sources."""
    from pathlib import Path
    def read(path,expected=None):
        path=Path(path)
        for part in [path,*path.parents]:
            if part.is_symlink() or getattr(part,'is_junction',lambda:False)():
                raise ValueError('LINKED_NORMATIVE_HISTORY_PATH')
        raw=path.read_bytes()
        if expected is not None and sha256(raw).hexdigest()!=expected:
            raise ValueError('NORMATIVE_HISTORY_FILE_INTEGRITY_MISMATCH')
        return json.loads(raw)
    binding=read(binding_path)
    if binding.get('schema')!='MAIS_NORMATIVE_REFERENCE_HISTORY_BINDING_V1' or binding.get('consumer_architecture')!='MAIS':
        raise ValueError('NORMATIVE_HISTORY_BINDING_SCOPE_REQUIRED')
    if binding.get('production_authority') is not False or binding.get('legal_certification') is not False:
        raise ValueError('DOCUMENTARY_HISTORY_CANNOT_GRANT_AUTHORITY')
    captures=read(binding['captures_path'],binding['captures_sha256'])
    observations=read(binding['observations_path'],binding['observations_sha256'])
    resolver=NormativeReferenceResolver(captures)
    for observation in observations:
        result=resolver.record_observation(observation)
        if result['state']!='RECORDED_WITH_ORIGINAL_FIELDS':
            raise ValueError('ARCHIVED_OBSERVATION_IDENTIFIER_CONFLICT_REQUIRES_REVIEW')
    return resolver
