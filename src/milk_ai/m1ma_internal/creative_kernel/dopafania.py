def evaluate(epiphany,agency=0.5,explanation_before=0.2):
    surprise=float(epiphany.get("strength",0.0));recognition=0.75 if epiphany.get("rupture_available") else 0.25
    coherence=0.75 if epiphany.get("candidate") else 0.25;affect=0.5;denom=max(0.1,float(explanation_before)+0.1)
    raw=(surprise*recognition*coherence*affect*max(0,min(1,agency)))/denom
    return {"design_heuristic":round(raw,4),"surprise":surprise,"recognition":recognition,"retrospective_coherence":coherence,"affective_intensity_placeholder":affect,"participant_agency":max(0,min(1,agency)),"prior_explanation":max(0,explanation_before),"neuroscience_claim":False,"definition":"ruptura de expectativa + reconhecimento + reorganização do sentido"}
