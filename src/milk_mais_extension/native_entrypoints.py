"""Explicit bindings to existing MAIS review, unknown custody and native security.

These APIs never automatically start services or grant publication permission.
Authentication and authorized graph retrieval remain responsibilities of the host.
"""
import json
from dataclasses import asdict
from .runtime import evaluate_request
from .security_cip import BoundCipSession
from .executor import ReauthorizingExecutor

def evaluate_native_request(**kwargs):
    from .evidence_boundary import evaluate
    from milk_ai.unknown_custody_v1 import UnknownItem,preserve
    milk_unknown_database=kwargs.pop('milk_unknown_database',None)
    milk_unknown_source_ref=kwargs.pop('milk_unknown_source_ref',None)
    if (milk_unknown_database is None) != (milk_unknown_source_ref is None):
        raise ValueError('EXPLICIT_UNKNOWN_STORE_AND_SOURCE_REFERENCE_REQUIRED')
    def retain(name,record):
        item=UnknownItem(term=name,introduced_by='CALLER_SUPPLIED_DOMAIN_RECORD',
                         context=json.dumps(record,ensure_ascii=False,allow_nan=False))
        result=asdict(preserve(item))
        if milk_unknown_database is not None:
            from milk_ai.unknown_durable_custody_v1 import store_unknown
            result['durable_custody']=store_unknown(item,milk_unknown_database,source_ref=milk_unknown_source_ref)
        return result
    if 'native_mais_review' in kwargs or 'native_unknown_preserve' in kwargs:
        raise ValueError('Native bindings are supplied by this entry point')
    return evaluate_request(native_mais_review=evaluate,native_unknown_preserve=retain,**kwargs)

def new_native_cip_session():
    from .evidence_boundary import evaluate
    from milk_ai import security_boundary_fabric_v1 as fabric
    return BoundCipSession(fabric,evaluate)

def native_governed_executor():
    from milk_ai import security_boundary_fabric_v1 as fabric
    from milk_ai.governed_action_executor import get_executor
    return ReauthorizingExecutor(get_executor(),fabric)


def native_cultural_memory(binding_path):
    """Explicit attributed documentary federation; no engines or authority transfer."""
    from .cultural_memory import load_memory
    return load_memory(binding_path)


def native_normative_history(binding_path):
    """Historical reference evidence; no cognitive, model or publication authority."""
    from .normative_reference_history import load_history
    return load_history(binding_path)
