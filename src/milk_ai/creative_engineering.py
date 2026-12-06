"""MILK additive creative execution engineering.

Keeps complete authorial/context records and alternatives, validates a registered
tool graph, and binds execution to a caller-provided trusted native review.
Does not replace CANOODlE, Bodger/Badger, M1MA, routing, MAIS or any existing engine.
No source snippets, subprocesses, vendor services or model downloads are executed.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib, json, math
import threading
from pathlib import Path
from typing import Callable

SCHEMA='milk.creative_engineering.source_preserving.v1'

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')).hexdigest()

def validate_graph(graph,definitions,output_nodes):
    """Validate the actual tool definitions supplied by an observed executor registry.
    Unknown nodes stay in the graph and become explicit investigation requirements.
    An accepted graph is structurally valid; artistic or runtime quality is separate.
    """
    if not isinstance(graph,dict) or not isinstance(definitions,dict):raise TypeError('EXPLICIT_WORKFLOW_AND_OBSERVED_DEFINITIONS_REQUIRED')
    original=deepcopy(graph);issues=[];dependencies={str(k):set() for k in graph}
    if len(graph)>1000:return {'graph_preserved':original,'issues':[{'code':'WORKFLOW_SIZE_REQUIRES_NATIVE_BUDGET_REVIEW'}],'structurally_valid':False,'unused_nodes_retained':list(graph),'definitions_sha256':digest(definitions),'graph_sha256':digest(graph),'runtime_execution_proven':False}
    if not isinstance(output_nodes,list):output_nodes=[]
    if not isinstance(output_nodes,list) or not output_nodes:issues.append({'code':'OUTPUT_NODES_REQUIRED'})
    for nid,node in graph.items():
        if not isinstance(nid,str) or not isinstance(node,dict):issues.append({'node':str(nid),'code':'NODE_SCHEMA'});continue
        definition=definitions.get(node.get('class_type'))
        if not isinstance(definition,dict):issues.append({'node':nid,'code':'EXECUTOR_CLASS_NOT_OBSERVED','literal_class':node.get('class_type')});continue
        inputs=node.get('inputs',{})
        if not isinstance(inputs,dict):issues.append({'node':nid,'code':'INPUT_SCHEMA'});continue
        declared=definition.get('input',{});required=declared.get('required',{});optional=declared.get('optional',{})
        for key in required:
            if key not in inputs:issues.append({'node':nid,'input':key,'code':'REQUIRED_INPUT'})
        for key,value in inputs.items():
            spec=required.get(key,optional.get(key))
            if spec is None:issues.append({'node':nid,'input':key,'code':'INPUT_NOT_IN_OBSERVED_DEFINITION'});continue
            if not isinstance(spec,(list,tuple)) or not spec:issues.append({'node':nid,'input':key,'code':'REGISTRY_INPUT_SPEC_UNVERIFIED'});continue
            wanted=spec[0];options=spec[1] if len(spec)>1 and isinstance(spec[1],dict) else {}
            link=isinstance(value,list) and len(value)==2 and isinstance(value[0],str) and type(value[1]) is int
            if link:
                parent,slot=value
                if parent not in graph:issues.append({'node':nid,'input':key,'code':'LINK_SOURCE_MISSING','source':parent});continue
                dependencies[nid].add(parent)
                if not isinstance(graph[parent],dict):issues.append({'node':nid,'input':key,'code':'SOURCE_NODE_SCHEMA'});continue
                parent_definition=definitions.get(graph[parent].get('class_type'),{})
                outputs=parent_definition.get('output',[])
                if not isinstance(outputs,(list,tuple)):issues.append({'node':nid,'input':key,'code':'REGISTRY_OUTPUT_SPEC_UNVERIFIED'});continue
                if not 0<=slot<len(outputs):issues.append({'node':nid,'input':key,'code':'OUTPUT_SLOT_MISSING'});continue
                if isinstance(wanted,str) and wanted!='*' and outputs[slot]!=wanted:
                    issues.append({'node':nid,'input':key,'code':'LINK_TYPE_MISMATCH','expected':wanted,'actual':outputs[slot]})
            elif options.get('forceInput'):
                issues.append({'node':nid,'input':key,'code':'FORCED_LINK_REQUIRED'})
            elif isinstance(wanted,list):
                if value not in wanted:issues.append({'node':nid,'input':key,'code':'ENUM_VALUE_NOT_REGISTERED','literal_value':deepcopy(value)})
            elif wanted=='INT':
                if type(value) is not int:issues.append({'node':nid,'input':key,'code':'INTEGER_REQUIRED'})
                elif ('min' in options and value<options['min']) or ('max' in options and value>options['max']):issues.append({'node':nid,'input':key,'code':'INTEGER_OUT_OF_RANGE'})
            elif wanted=='FLOAT':
                if type(value) not in (int,float) or not math.isfinite(value):issues.append({'node':nid,'input':key,'code':'FINITE_NUMBER_REQUIRED'})
                elif ('min' in options and value<options['min']) or ('max' in options and value>options['max']):issues.append({'node':nid,'input':key,'code':'NUMBER_OUT_OF_RANGE'})
            elif wanted=='STRING':
                if not isinstance(value,str):issues.append({'node':nid,'input':key,'code':'STRING_REQUIRED'})
            elif wanted=='BOOLEAN':
                if type(value) is not bool:issues.append({'node':nid,'input':key,'code':'BOOLEAN_REQUIRED'})
            elif options.get('forceInput') or wanted not in ('INT','FLOAT','STRING','BOOLEAN'):
                issues.append({'node':nid,'input':key,'code':'TYPED_LINK_OR_NATIVE_VERIFIER_REQUIRED','type':wanted})
    waiting={n:set(parents) for n,parents in dependencies.items()};ready=[n for n,parents in waiting.items() if not parents]
    downstream={n:set() for n in dependencies}
    for n,parents in dependencies.items():
        for parent in parents:downstream.setdefault(parent,set()).add(n)
    consumed=set()
    while ready:
        n=ready.pop();consumed.add(n)
        for child in downstream.get(n,()):
            waiting[child].discard(n)
            if not waiting[child] and child not in consumed:ready.append(child)
    cycle_or_dependants=sorted(set(dependencies)-consumed)
    if cycle_or_dependants:issues.append({'code':'CYCLIC_TOOL_EXECUTION_GRAPH','cycle_or_dependent_nodes':cycle_or_dependants})
    reachable=set()
    def collect(n):
        todo=[n]
        while todo:
            current=todo.pop()
            if current in reachable:continue
            reachable.add(current);todo.extend(dependencies.get(current,()))
    for n in output_nodes or []:
        if n not in graph:issues.append({'code':'OUTPUT_NODE_MISSING','node':n})
        else:collect(n)
    unused=sorted(set(graph)-reachable)
    if unused:issues.append({'code':'DECLARED_NODES_OUTSIDE_OUTPUT_PATH','nodes':unused,'nodes_preserved':True})
    if graph!=original:raise RuntimeError('INPUT_GRAPH_MUTATED')
    return {'graph_preserved':original,'issues':issues,'structurally_valid':not issues,'unused_nodes_retained':unused,
            'definitions_sha256':digest(definitions),'graph_sha256':digest(graph),'runtime_execution_proven':False}

@dataclass(frozen=True)
class RegisteredExecutor:
    name:str
    implementation_sha256:str
    native_execute:Callable
    observed_definitions:dict
    processing_region:str
    uses_external_service:bool
    contract_version:str

class CreativeEngineering:
    def __init__(self,*,reference_memory,native_review,native_result_review,episode_store):
        """Callbacks must be installed trusted code, never callbacks read from sources.
        This component provides no independent authentication or legal certification.
        """
        self.reference_memory=reference_memory
        self.native_review=native_review
        self.native_result_review=native_result_review
        self.episode_store=episode_store
        self.executors={}
        self._lock=threading.RLock()
        self._started=set()
        self._completed={}
    def register_executor(self,entry):
        if not isinstance(entry,RegisteredExecutor):raise TypeError('TYPED_EXECUTOR_REGISTRATION_REQUIRED')
        if not isinstance(entry.implementation_sha256,str) or len(entry.implementation_sha256)!=64 or any(c not in '0123456789abcdef' for c in entry.implementation_sha256):raise ValueError('EXECUTOR_IMPLEMENTATION_HASH_REQUIRED')
        if not callable(entry.native_execute) or not entry.contract_version:raise ValueError('NATIVE_EXECUTOR_CONTRACT_REQUIRED')
        if entry.name in self.executors:raise ValueError('EXISTING_EXECUTOR_NOT_REPLACED')
        self.executors[entry.name]=entry
    def compile(self,request,*,source_ids,alternatives):
        if not isinstance(request,dict) or not isinstance(source_ids,list) or not isinstance(alternatives,list):raise TypeError('EXPLICIT_CREATIVE_REQUEST_REQUIRED')
        sources=[];open_needs=[]
        for sid in source_ids:
            try:sources.append(deepcopy(self.reference_memory.document(sid)))
            except KeyError:open_needs.append({'source_id_literal':sid,'state':'SOURCE_TO_RECOVER','discarded':False})
        branches=[]
        for alternative in alternatives:
            candidate=deepcopy(alternative);executor=self.executors.get(candidate.get('executor'))
            if executor is None:
                branches.append({'original_alternative':candidate,'state':'EXECUTOR_TO_LOCATE','original_preserved':True});continue
            graph=deepcopy(candidate.get('workflow',{}))
            if not isinstance(graph,dict):raise TypeError('WORKFLOW_GRAPH_REQUIRED')
            assessed=validate_graph(graph,executor.observed_definitions,candidate.get('output_nodes',[]))
            branches.append({'original_alternative':candidate,'state':'STRUCTURAL_REVIEW' if assessed['issues'] else 'AWAIT_NATIVE_REVIEW',
                'graph_assessment':assessed,'executor_contract_version':executor.contract_version,'executor_hash':executor.implementation_sha256,
                'processing_region':executor.processing_region,'uses_external_service':executor.uses_external_service})
        plan={'schema':SCHEMA,'request_original':deepcopy(request),'source_ids_original':deepcopy(source_ids),'complete_sources':sources,
            'alternatives_original':deepcopy(alternatives),'branches':branches,'open_needs':open_needs,
            'silence_legitimate':request.get('expression_state')=='SILENCE','unknowns_not_discarded':True,'weights_changed':False,
            'production_authority':False,'model_selection_performed':False,'new_engine_ownership_inferred':False}
        plan['plan_sha256']=digest(plan)
        self.episode_store(deepcopy({'event':'CREATIVE_PLAN_PRESERVED','plan':plan}))
        return plan
    def relate(self,plan,records):
        """Retain proposed semantic relations and validate exact source anchors.
        Citation integrity never establishes the truth of an interpretation.
        Knowledge relations may be cyclic; execution DAG constraints do not apply.
        """
        if not isinstance(records,list):raise TypeError('EXPLICIT_RELATION_RECORDS_REQUIRED')
        base={k:v for k,v in plan.items() if k!='plan_sha256'}
        if digest(base)!=plan.get('plan_sha256'):raise ValueError('PLAN_CHANGED_REQUIRES_REVIEW')
        documents={s['source_id']:s for s in plan['complete_sources']};relations=[]
        for original in records:
            if not isinstance(original,dict):raise TypeError('RELATION_OBJECT_REQUIRED')
            record=deepcopy(original);issues=[];anchors=record.get('source_anchors',[])
            if not isinstance(anchors,list):issues.append('SOURCE_ANCHOR_SCHEMA');anchors=[]
            if not anchors:issues.append('SOURCE_ANCHORS_TO_RESEARCH')
            for anchor in anchors:
                if not isinstance(anchor,dict):issues.append('SOURCE_ANCHOR_SCHEMA');continue
                source=documents.get(anchor.get('source_id'));lo=anchor.get('start_char');hi=anchor.get('end_char')
                if source is None:issues.append('SOURCE_NOT_YET_RECOVERED');continue
                if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=len(source['text']):issues.append('SOURCE_RANGE_NOT_VERIFIED');continue
                if hashlib.sha256(source['text'][lo:hi].encode('utf8')).hexdigest()!=anchor.get('excerpt_sha256'):issues.append('SOURCE_EXCERPT_HASH_MISMATCH')
            if record.get('human_identity_inferred') is True:issues.append('INFERRED_HUMAN_IDENTITY_NOT_AN_AUTHORIZED_CREATIVE_RELATION')
            if record.get('silence_interpretation') is not None:issues.append('SILENCE_SEMANTIC_ATTRIBUTION_NOT_AUTHORIZED')
            relations.append({'original_relation':record,'source_anchor_integrity':'UNVERIFIED' if issues else 'VERIFIED',
                'issues':issues,'interpretation_truth_verified':False,'automatic_publication':False,'relation_not_discarded':True})
        revised=deepcopy(base);revised.setdefault('semantic_relation_versions',[]).append({'parent_plan_sha256':plan['plan_sha256'],'relations':relations})
        revised['plan_sha256']=digest(revised)
        self.episode_store({'event':'CREATIVE_SEMANTIC_RELATIONS_RETAINED','parent_plan_sha256':plan['plan_sha256'],'plan':deepcopy(revised)})
        return revised
    def execute(self,plan,branch_index):
        frozen=deepcopy(plan);unsigned={k:v for k,v in plan.items() if k!='plan_sha256'}
        if digest(unsigned)!=plan.get('plan_sha256'):raise ValueError('PLAN_CHANGED_REQUIRES_REVIEW')
        if plan['silence_legitimate']:
            result={'state':'SILENCE','legitimate_actuation':True,'semantic_inference':None,'consent':None,'tool_execution':False}
            self.episode_store({'event':'LEGITIMATE_SILENT_ACTUATION','plan_sha256':plan['plan_sha256'],'result':deepcopy(result)});return result
        if type(branch_index) is not int or not 0<=branch_index<len(plan['branches']):raise ValueError('EXPLICIT_BRANCH_REQUIRED')
        branch=plan['branches'][branch_index];original=branch['original_alternative'];entry=self.executors.get(original.get('executor'))
        if not entry or branch['state']!='AWAIT_NATIVE_REVIEW' or plan['open_needs']:
            result={'state':'CONTINUE_SOURCE_OR_EXECUTOR_RESEARCH','plan_preserved':frozen,'branch_index':branch_index,'tool_execution':False}
            self.episode_store({'event':'CREATIVE_RESEARCH_CONTINUES','result':deepcopy(result)});return result
        if entry.implementation_sha256!=branch['executor_hash'] or entry.contract_version!=branch['executor_contract_version'] or digest(entry.observed_definitions)!=branch['graph_assessment']['definitions_sha256']:
            raise ValueError('EXECUTOR_OR_DEFINITIONS_CHANGED_REQUIRES_REVIEW')
        assessments=[r for version in plan.get('semantic_relation_versions',[]) for r in version['relations']]
        prohibited={'INFERRED_HUMAN_IDENTITY_NOT_AN_AUTHORIZED_CREATIVE_RELATION','SILENCE_SEMANTIC_ATTRIBUTION_NOT_AUTHORIZED'}
        if any(prohibited.intersection(r['issues']) for r in assessments):
            result={'state':'RELATIONAL_CORRECTION_REQUIRED','plan_preserved':frozen,'branch_index':branch_index,'tool_execution':False,
                'relations_retained_for_correction':True}
            self.episode_store({'event':'CREATIVE_RELATIONAL_CORRECTION','result':deepcopy(result)});return result
        # Native governance keeps its own authority and checks the exact payload.
        review_payload={'plan_sha256':plan['plan_sha256'],'branch_index':branch_index,
            'request':plan['request_original'],'executor':entry.name,'implementation_sha256':entry.implementation_sha256,
            'workflow':original['workflow'],'processing_region':entry.processing_region,'external_service':entry.uses_external_service,
            'source_control_references':[{'source_id':s['source_id'],'provenance':deepcopy(s.get('provenance',{})),'complete_text_sha256':hashlib.sha256(s['text'].encode('utf8')).hexdigest()} for s in plan['complete_sources']],
            'semantic_relation_assessments':[{'relation_sha256':digest(r['original_relation']),'source_anchor_integrity':r['source_anchor_integrity'],'issues':list(r['issues']),'interpretation_truth_verified':False} for r in assessments],
            'private_source_bodies_not_in_review_envelope':True}
        review_hash=digest(review_payload);review=self.native_review(deepcopy(review_payload))
        if not isinstance(review,dict) or review.get('allow_execution') is not True or review.get('plan_sha256')!=plan['plan_sha256'] or review.get('branch_index')!=branch_index or review.get('review_request_sha256')!=review_hash:
            result={'state':'NATIVE_REVIEW_REQUIRED','review':deepcopy(review),'tool_execution':False,'plan_sha256':plan['plan_sha256']}
            self.episode_store({'event':'NATIVE_CREATIVE_REVIEW','result':deepcopy(result)});return result
        execution_key=(plan['plan_sha256'],branch_index)
        with self._lock:
            if execution_key in self._completed:
                repeated=deepcopy(self._completed[execution_key]);repeated['reused_execution_receipt']=True;return repeated
            if execution_key in self._started:raise RuntimeError('EXECUTION_ALREADY_STARTED_REQUIRES_NATIVE_RECONCILIATION')
            self.episode_store({'event':'CREATIVE_EXECUTION_STARTED','plan_sha256':plan['plan_sha256'],'branch_index':branch_index,
                'executor':entry.name,'executor_hash':entry.implementation_sha256,'review_request_sha256':review_hash,'native_review':deepcopy(review)})
            self._started.add(execution_key)
        try:
            output=entry.native_execute(deepcopy(original['workflow']),deepcopy(plan['request_original']))
            validation=self.native_result_review(deepcopy(output),deepcopy(plan),branch_index)
            if not isinstance(validation,dict) or validation.get('accepted') is not True:
                result={'state':'OUTPUT_RETAINED_FOR_CORRECTION','output':deepcopy(output),'validation':deepcopy(validation),'tool_execution':True,'capability_certified':False}
            else:result={'state':'EXECUTED_AND_VERIFIED_WITHIN_DECLARED_SCOPE','output':deepcopy(output),'validation':deepcopy(validation),'tool_execution':True,'whole_architecture_certified':False,'weights_changed':False}
        except Exception as e:
            result={'state':'EXECUTION_FAILURE_RETAINED','error_type':type(e).__name__,'detail':str(e),'tool_execution':True,'failed_episode_not_discarded':True}
        if plan!=frozen:raise RuntimeError('CREATIVE_PLAN_MUTATED')
        result['plan_sha256']=plan['plan_sha256'];result['branch_index']=branch_index
        self.episode_store({'event':'CREATIVE_EXECUTION_RESULT','executor':entry.name,'executor_hash':entry.implementation_sha256,'result':deepcopy(result)})
        with self._lock:self._completed[execution_key]=deepcopy(result)
        return result

def install_runtime_bridge(runtime_class):
    """Expose explicit factories; leave existing methods and motors intact."""
    name='create_creative_engineering_session'
    if hasattr(runtime_class,name):raise RuntimeError('EXISTING_CREATIVE_INTERFACE_NOT_REPLACED')
    def factory(self,*,native_review,native_result_review,episode_store):
        from .technical_reference_memory import TechnicalReferenceMemory
        binding=self.state_dir/'data'/'milk_technical_reference_memory'/'MEMORY_BINDING.json'
        return CreativeEngineering(reference_memory=TechnicalReferenceMemory(binding.resolve(strict=True)),native_review=native_review,
            native_result_review=native_result_review,episode_store=episode_store)
    setattr(runtime_class,name,factory)
    private_name='create_private_creative_engineering_session'
    if hasattr(runtime_class,private_name):raise RuntimeError('EXISTING_PRIVATE_CREATIVE_INTERFACE_NOT_REPLACED')
    def private_factory(self,*,learning_ledger,native_review,native_result_review):
        """Bind complete creative episodes to the native continuous-learning ledger.

        This is a custody boundary only. It grants no model, executor, publication,
        training or external-transfer authority.
        """
        from .continuous_learning import ContinuousLearningLedger, SCHEMA as LEARNING_SCHEMA
        if not isinstance(learning_ledger,ContinuousLearningLedger):
            raise TypeError('NATIVE_CONTINUOUS_LEARNING_LEDGER_REQUIRED')
        checkpoint=learning_ledger.verify()
        if checkpoint.get('scope')!='LOCAL_HASH_CHAIN_NOT_EXTERNAL_AUTHORITY_OR_RETENTION_GUARANTEE':
            raise ValueError('UNRECOGNIZED_PRIVATE_LEDGER_SCOPE')
        def private_episode_store(record):
            return learning_ledger.append({
                'event':'PRIVATE_CREATIVE_CUSTODY',
                'schema':LEARNING_SCHEMA,
                'creative_event_original':deepcopy(record),
                'private_custody':True,
                'external_transfer_authorized':False,
                'publication_authorized':False,
                'training_authorized':False,
            })
        session=factory(self,native_review=native_review,native_result_review=native_result_review,
                        episode_store=private_episode_store)
        session.private_custody_checkpoint=checkpoint
        return session
    setattr(runtime_class,private_name,private_factory)
    return {'installed_interface':name,'installed_private_interface':private_name,
            'existing_runtime_methods_replaced':False,'new_model_or_training_authority':False,
            'private_storage_cryptographically_encrypted':False}
