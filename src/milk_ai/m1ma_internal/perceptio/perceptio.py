from __future__ import annotations
from .contracts import Decision, GateResult, Layer
AXES={'acuidade_visual','sensibilidade_auditiva','consciencia_tactil','intuicao_olfativa','discernimento_gustativo','equilibrio_proprioceptivo','clareza_mental'}
def validate_perceptio(record:dict)->GateResult:
    reasons=[]
    axis=record.get('axis')
    if axis not in AXES: reasons.append('invalid_axis')
    if record.get('human_score') is not None: reasons.append('human_scoring_forbidden')
    if record.get('psychological_profile'): reasons.append('psychological_profile_forbidden')
    identifiable=bool(record.get('person_identifiable') or record.get('voice_identifiable') or record.get('precise_person_location'))
    consent=record.get('consent') is True
    layer=record.get('layer','invisible')
    if identifiable and not consent and layer=='public': reasons.append('public_sensitive_without_consent')
    if record.get('withdrawal_supported') is False: reasons.append('withdrawal_path_required')
    if any(r in reasons for r in ('human_scoring_forbidden','psychological_profile_forbidden','public_sensitive_without_consent')):
        return GateResult(False,Decision.HOLD,tuple(reasons))
    if reasons: return GateResult(False,Decision.REVIEW,tuple(reasons))
    return GateResult(True,Decision.PUBLISH if layer=='public' else Decision.REVIEW,())
