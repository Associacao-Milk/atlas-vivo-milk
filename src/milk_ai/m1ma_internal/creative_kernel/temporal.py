from .contracts import TemporalState
def temporalize(content,prior_trace):
    prot=["possível deslocamento de sentido","possível gesto/resposta do participante"];low=content.lower()
    if any(x in low for x in ("se ","quando","depois","amanhã","amanha","esper")):prot.insert(0,"expectativa explicitamente sugerida pela entrada")
    return TemporalState(tuple(prior_trace[-5:]),content[:240],tuple(dict.fromkeys(prot)),True)
