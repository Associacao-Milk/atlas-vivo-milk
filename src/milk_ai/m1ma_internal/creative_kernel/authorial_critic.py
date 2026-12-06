from .utils import tokens
def critique(content,resonances,counterpoint):
    vocab=len(set(tokens(content)));defended=sum(1 for r in resonances if r.get("score",0)>0 and r.get("bridge"));plurality=len(counterpoint)
    novelty=min(1.0,(vocab/80.0)*0.35+(defended/6.0)*0.35+(plurality/7.0)*0.30)
    return {"role":"NOVELTY_GUARD_NOT_AUTHORSHIP_AUTHENTICATOR","novelty_proxy":round(novelty,3),"defended_resonances":defended,"counterpoint_axes":plurality,"authorship_verified":False,"human_validation_required":True}
