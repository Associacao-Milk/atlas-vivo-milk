from .utils import SENSITIVE_MARKERS
def enforce_self_assertion(context,self_asserted):
    ignored={k:context[k] for k in SENSITIVE_MARKERS if k in context and k not in self_asserted}
    return {"sensitive_inference_allowed":False,"self_asserted_only":True,"ignored_unasserted_sensitive_fields":sorted(ignored),"ontological_aperture":True,"human_sovereignty":True}
