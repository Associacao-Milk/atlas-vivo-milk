"""Seven authorial domain contracts, executable validation and lossless context transport.

These are domain services, not seven newly trained models. Evidence references are
checked structurally; a trusted verifier must establish their truth and authority.
"""
from copy import deepcopy
import hashlib,json,math

DOMAINS=('institutional','territorial','context','portuguese_interop','cultural_scientific','ethical_equity','operational_security')
FIELDS={
 'institutional':('legal_name','authorship_records','institutional_evidence','approved_policies'),
 'territorial':('id','type','literal','territorial_context','temporal_context','provenance','rights','variants','contestation'),
 'context':('entity','context_uri','model_ref','source_record'),
 'portuguese_interop':('use_case','national_model_lookup','mapping_evidence','jurisdiction','source_version'),
 'cultural_scientific':('asset_id','source_ref','rights_state','authorship','metadata','publication_state'),
 'ethical_equity':('purpose','human_proponents','community_authority','participation_options','withdrawal_route','unknown_custody'),
 'operational_security':('access','supply_chain','data','ai_tools','operations')}
CONTROL_FIELDS={
 'access':('mfa','rbac','least_privilege','secret_rotation','human_write_approval'),
 'supply_chain':('sbom','dependency_pinning','secret_scan','review','reproducible_build'),
 'data':('classification','encryption','retention','exfiltration_control','restore_test'),
 'ai_tools':('model_inventory','model_licenses','processing_region','injection_test','output_validation','tool_permissions'),
 'operations':('monitoring','incident_playbook','revocation','rollback','recovery_targets','forensic_evidence')}

def digest(value):
 return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def valid_evidence(value):
 return isinstance(value,dict) and value.get('state')=='VERIFIED' and isinstance(value.get('reference'),str) and bool(value['reference']) and isinstance(value.get('verifier'),str) and bool(value['verifier'])

def inspect(domain,record):
 if domain not in DOMAINS:raise ValueError('Unknown domain is retained for investigation by caller')
 if not isinstance(record,dict):raise ValueError('Explicit domain record required')
 original=deepcopy(record);issues=[]
 def issue(code):issues.append(code)
 for field in FIELDS[domain]:
  if field not in record:issue('MISSING:'+field)
 if domain=='institutional':
  if not valid_evidence(record.get('institutional_evidence')):issue('INSTITUTIONAL_EVIDENCE_PENDING')
  if not isinstance(record.get('authorship_records'),list) or not record.get('authorship_records'):issue('SEPARATE_AUTHORSHIP_REQUIRED')
 elif domain=='territorial':
  if record.get('inferred_identity') is not None:issue('FORCED_IDENTITY_INFERENCE')
  if record.get('absence_equals_nonexistence'):issue('ABSENCE_IS_NOT_NONEXISTENCE')
  if not isinstance(record.get('variants'),list):issue('VARIANTS_MUST_REMAIN_ADDRESSABLE')
 elif domain=='context':
  entity=record.get('entity',{})
  if not isinstance(entity,dict) or not isinstance(entity.get('id'),str) or not isinstance(entity.get('type'),str):issue('ENTITY_ID_TYPE_REQUIRED')
  if not isinstance(record.get('source_record'),dict):issue('LOSSLESS_ORIGINAL_REQUIRED')
 elif domain=='portuguese_interop':
  lookup=record.get('national_model_lookup',{})
  if not isinstance(lookup,dict) or lookup.get('state') not in ('LOCATED','NOT_LOCATED_AFTER_SEARCH'):issue('NATIONAL_MODEL_SEARCH_PENDING')
  elif lookup['state']=='LOCATED' and record.get('mapping_basis')!='NATIONAL_MODEL':issue('NATIONAL_MODEL_PRECEDENCE')
  if not valid_evidence(record.get('mapping_evidence')):issue('MAPPING_ROUNDTRIP_PROOF_REQUIRED')
  if record.get('funding_guaranteed'):issue('NO_FUNDING_GUARANTEE')
 elif domain=='cultural_scientific':
  if record.get('publication_state')=='PUBLISHED' and not valid_evidence(record.get('publication_evidence')):issue('PUBLICATION_NOT_PROVEN')
  metadata=record.get('metadata')
  if not isinstance(metadata,dict):issue('METADATA_OBJECT_REQUIRED')
  elif metadata.get('doi') and not valid_evidence(record.get('doi_evidence')):issue('DOI_NOT_PROVEN')
  if record.get('automated_authenticity_certification'):issue('NO_AUTOMATED_AUTHENTICITY')
 elif domain=='ethical_equity':
  if record.get('score_people') or record.get('infer_identity'):issue('NO_HUMAN_SCORING_OR_FORCED_IDENTITY')
  if record.get('silence_is_consent'):issue('SILENCE_IS_NOT_CONSENT')
  for field,code in (
   ('silence_is_refusal','SILENCE_IS_NOT_REFUSAL'),
   ('silence_is_absence','SILENCE_IS_NOT_ABSENCE'),
   ('silence_is_missing','SILENCE_IS_NOT_MISSING'),
   ('silence_is_unknown','SILENCE_IS_NOT_UNKNOWN'),
   ('silence_is_empty','SILENCE_IS_NOT_EMPTY'),
  ):
   if record.get(field):issue(code)
  if record.get('choice_state')=='SILENCE':
   if record.get('legitimate_actuation') is not True:issue('SILENCE_EXPRESSION_MUST_REMAIN_LEGITIMATE')
   if record.get('semantic_inference') is not None:issue('NO_INFERENCE_FROM_SILENCE')
   if record.get('consent') is not None:issue('NO_CONSENT_FROM_SILENCE')
   if record.get('refusal') is not None:issue('NO_REFUSAL_FROM_SILENCE')
   if record.get('publication_authorised') is not False:issue('SILENCE_DOES_NOT_AUTHORISE_PUBLICATION')
   if record.get('automatic_followup_authorized') is not False:issue('SILENCE_DOES_NOT_AUTHORISE_FOLLOWUP')
  if not isinstance(record.get('participation_options'),list) or not record.get('participation_options'):issue('PARTICIPATION_OPTIONS_REQUIRED')
  custody=record.get('unknown_custody')
  if not isinstance(custody,dict):issue('UNKNOWN_CUSTODY_RECORD_REQUIRED')
  elif custody.get('discard_unknown'):issue('UNKNOWN_MUST_REMAIN_IN_CUSTODY')
 elif domain=='operational_security':
  for layer,controls in CONTROL_FIELDS.items():
   evidence=record.get(layer,{})
   if not isinstance(evidence,dict):issue('INVALID_SECURITY_LAYER:'+layer);continue
   for control in controls:
    if not valid_evidence(evidence.get(control)):issue('CONTROL_EVIDENCE_PENDING:'+layer+':'+control)
 assert record==original
 return dict(domain=domain,decision='REVIEW' if issues else 'CONTRACT_STRUCTURALLY_SATISFIED',issues=issues,
             original_preserved=deepcopy(record),record_sha256=digest(record),evidence_truth_verified=False,
             production_authority=False,legal_certification=False)

def context_export(source,*,entity_id,entity_type,context_uri):
 """NGSI-LD-shaped candidate envelope; original retained, not standards-certified."""
 return {'id':entity_id,'type':entity_type,'@context':context_uri,
         'milkOriginal':{'type':'Property','value':deepcopy(source)},
         'milkSourceDigest':{'type':'Property','value':digest(source)}}

def context_restore(envelope):
 source=deepcopy(envelope['milkOriginal']['value'])
 if digest(source)!=envelope['milkSourceDigest']['value']:raise ValueError('ORIGINAL_DIGEST_MISMATCH')
 return source

def vigilance(previous,current):
 """Observe changed/missing evidence without pretending a missing record ceased to exist."""
 changes=[]
 for domain in DOMAINS:
  if domain not in current:
   changes.append(dict(domain=domain,state='UNOBSERVED_RETAIN_PREVIOUS',previous=deepcopy(previous.get(domain))))
  elif domain not in previous or digest(previous[domain])!=digest(current[domain]):
   changes.append(dict(domain=domain,state='CHANGED_REQUIRES_REVIEW',assessment=inspect(domain,current[domain])))
 return dict(changes=changes,previous_preserved=deepcopy(previous),authority='OBSERVE_ONLY',
             private_payload_exported=False,automated_remediation=False)
