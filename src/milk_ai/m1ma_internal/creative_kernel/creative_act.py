from .contracts import CreativeInput,CreativeResult
from .utils import fingerprint
from .suspension import suspend
from .noema import constitute
from .temporal import temporalize
from .listening import multiple_listenings
from .counterpoint import build_counterpoint
from .resonance import resonate
from .epiphany import detect_epiphany
from .dopafania import evaluate as evaluate_dopafania
from .authorial_critic import critique
from .genesis import genesis_trace
from .memory import ReadOnlyCorpus
from .safety import enforce_self_assertion
class M1MACreativeKernel:
    def __init__(self,memory_roots=None):self.memory=ReadOnlyCorpus(memory_roots or [])
    def creative_act(self,inp):
        if not inp.content or not inp.content.strip():raise ValueError("EMPTY_CREATIVE_INPUT")
        safety=enforce_self_assertion(inp.context,inp.self_asserted_attributes);suspension=suspend(inp.content,inp.modality)
        noemata=constitute(suspension,inp.content);temporal=temporalize(inp.content,inp.prior_trace);listenings=multiple_listenings(inp.content,inp.self_asserted_attributes)
        counterpoint=build_counterpoint(inp.content);evidence=self.memory.retrieve(inp.content,k=8);resonances=resonate(inp.content,evidence)
        epiphany=detect_epiphany(inp.content,resonances,temporal);dopafania=evaluate_dopafania(epiphany,float(inp.context.get("participant_agency",0.5)),float(inp.context.get("prior_explanation",0.2)))
        critic=critique(inp.content,resonances,counterpoint);trace=genesis_trace(inp.content,suspension,noemata,temporal,resonances)
        return CreativeResult(fingerprint(inp.content),suspension,noemata,temporal,listenings,counterpoint,resonances,epiphany,dopafania,critic,evidence,trace,safety)
