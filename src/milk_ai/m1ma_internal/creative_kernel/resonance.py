from .utils import lexical_signature
def resonate(content,evidence):
    sig=lexical_signature(content,8);out=[]
    for ev in evidence[:6]:
        ewords=lexical_signature(ev.excerpt,8);bridge=[x for x in sig if x in ewords]
        out.append({"with":ev.source,"bridge":bridge,"relation":"defensável por sobreposição lexical/contextual" if bridge else "analogia fraca; requer validação humana","excerpt":ev.excerpt[:240],"score":ev.score})
    if not out:out.append({"with":"NO_CORPUS_MATCH","bridge":[],"relation":"não inventar ressonância documental; manter abertura","excerpt":"","score":0.0})
    return out
