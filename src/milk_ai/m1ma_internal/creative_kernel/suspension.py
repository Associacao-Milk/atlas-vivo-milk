import re
from .utils import lexical_signature
ABSENCE=("silêncio","silencio","ausência","ausencia","vazio","falta","desaparec")
BODY=("corpo","mão","mao","pé","pe","olho","orelha","pele","gesto","respiração","respiracao")
MATERIAL=("pedra","asfalto","madeira","metal","tecido","papel","vidro","água","agua","barro","cimento")
def suspend(content,modality):
    clean=re.sub(r"\s+"," ",content).strip();low=clean.lower()
    return {"observations":{"modality":modality,"surface_length":len(clean),"lexical_signals":lexical_signature(clean,16),"absence_signals":[x for x in ABSENCE if x in low],"body_signals":[x for x in BODY if x in low],"material_signals":[x for x in MATERIAL if x in low]},"premature_meaning_withheld":True,"rule":"OBSERVE_BEFORE_INTERPRET"}
