from .contracts import Noema
def constitute(suspension,content):
    obs=suspension["observations"];out=[];sig=obs.get("lexical_signals",[])
    if sig:out.append(Noema("configuração verbal/material","lexical_signals="+",".join(sig[:6])))
    if obs.get("material_signals"):out.append(Noema("coisa material em relação","material_signals="+",".join(obs["material_signals"])))
    if obs.get("body_signals"):out.append(Noema("acontecimento corporal","body_signals="+",".join(obs["body_signals"])))
    if obs.get("absence_signals"):out.append(Noema("presença dada pela ausência","absence_signals="+",".join(obs["absence_signals"])))
    out.append(Noema("objecto ainda aberto a múltiplos modos de aparecimento","suspensão fenomenológica"))
    seen=set();ded=[]
    for x in out:
        if x.appearance not in seen:seen.add(x.appearance);ded.append(x)
    return ded
