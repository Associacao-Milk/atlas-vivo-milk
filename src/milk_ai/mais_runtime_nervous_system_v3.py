from __future__ import annotations
from pathlib import Path
import functools, time

from milk_ai.mais_event_store_v3 import MAISEventStore, fingerprint

_PATCHED={}

TARGETS=(
    ("milk_ai.retrieval","HybridRetriever","search","RETRIEVAL"),
    ("milk_ai.specialist_neural_council","SpecialistNeuralCouncil","evaluate","COUNCIL"),
    ("milk_ai.pareto_meta_router_shadow","ParetoMetaRouterShadow","evaluate","META_ROUTER"),
    ("milk_ai.runtime_ranking_bus","ParetoBandAuthorityBus","apply","RANKING_BUS"),
    ("milk_ai.runtime_research_bridge","RuntimeResearchBridge","contextualize_question","RUNTIME_BRIDGE"),
)

def _wrap(cls, method_name: str, domain: str, store: MAISEventStore):
    key=(cls,method_name)
    if key in _PATCHED:
        return "ALREADY_PATCHED"
    original=getattr(cls,method_name,None)
    if not callable(original):
        return "MISSING"

    @functools.wraps(original)
    def wrapped(self,*args,**kwargs):
        t0=time.perf_counter()
        status="OBSERVED"
        result_type=None
        try:
            result=original(self,*args,**kwargs)
            result_type=type(result).__name__
            return result
        except Exception:
            status="ERROR_OBSERVED"
            raise
        finally:
            duration=(time.perf_counter()-t0)*1000.0
            first=args[0] if args else kwargs if kwargs else ""
            store.append_metadata(
                domain=domain,
                component=cls.__name__,
                operation=method_name,
                duration_ms=round(duration,3),
                input_fingerprint=fingerprint(first),
                result_type=result_type,
                status=status,
            )

    setattr(cls,method_name,wrapped)
    _PATCHED[key]=original
    return "PATCHED"

def activate(root: Path) -> dict:
    import importlib
    store=MAISEventStore(Path(root))
    results=[]
    for module_name,class_name,method_name,domain in TARGETS:
        try:
            mod=importlib.import_module(module_name)
            cls=getattr(mod,class_name)
            state=_wrap(cls,method_name,domain,store)
            results.append({
                "module":module_name,"class":class_name,"method":method_name,
                "domain":domain,"state":state
            })
        except BaseException as exc:
            results.append({
                "module":module_name,"class":class_name,"method":method_name,
                "domain":domain,"state":"FAILED_TO_ATTACH",
                "error":f"{type(exc).__name__}: {exc}"
            })
    return {
        "schema":"milk.mais.runtime_activation.v3",
        "targets":results,
        "production_authority":False,
        "training_authority":False,
        "network_authority":False,
        "payload_capture":False,
    }

def deactivate() -> int:
    restored=0
    for (cls,name),original in list(_PATCHED.items()):
        setattr(cls,name,original)
        restored+=1
        del _PATCHED[(cls,name)]
    return restored
