def detect_epiphany(content,resonances,temporal):
    defended=[r for r in resonances if r.get("score",0)>0 and r.get("bridge")]
    strength=min(1.0,0.18*len(defended)+(0.12 if temporal.rupture_possible else 0))
    return {"rupture_available":bool(defended) and temporal.rupture_possible,"strength":round(strength,3),"rule":"SURPRISE_MUST_REMAIN_GROUNDED","candidate":"aproximar relações defendidas pelo corpus e verificar se a expectativa inicial precisa ser recomposta" if defended else "sem evidência suficiente para epifania documental"}
