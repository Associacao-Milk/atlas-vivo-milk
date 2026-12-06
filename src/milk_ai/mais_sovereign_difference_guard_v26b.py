from __future__ import annotations

from typing import Any, Mapping
import json, math

SCHEMA = "milk.mais.sovereign_difference_guard.v26a"
AUTHORITY = "ADVISORY_ONLY"
PRODUCTION_AUTHORITY = False
RUNTIME_AUTHORITY = False
TRAINING_AUTHORITY = False
IDENTITY_INFERENCE_AUTHORITY = False
DIAGNOSTIC_AUTHORITY = False

NORMATIVE_SOURCES = {
    "EU_AI_ACT_ART5": {"tier":"BINDING_LAW","scope":"EU","role":"prohibited-practices boundary; no social scoring and bounded criminal-risk prohibition"},
    "EU_CHARTER_ART21": {"tier":"PRIMARY_RIGHTS","scope":"EU","role":"non-discrimination"},
    "EU_CHARTER_ART24": {"tier":"PRIMARY_RIGHTS","scope":"EU","role":"rights and best interests of the child"},
    "CRPD": {"tier":"BINDING_TREATY","scope":"UN","role":"dignity, autonomy, accessibility, participation, respect for difference"},
    "FARO": {"tier":"FRAMEWORK_TREATY","scope":"COUNCIL_OF_EUROPE","role":"heritage, human rights, democracy, heritage communities and shared responsibility"},
    "UNESCO_2003": {"tier":"BINDING_TREATY","scope":"UNESCO","role":"community-recognized intangible heritage and participation in safeguarding"},
    "UNESCO_ETHICS_ICH": {"tier":"ETHICAL_GUIDANCE","scope":"UNESCO","role":"community role, dialogue, negotiation and informed consent in safeguarding interactions"},
    "UNGEGN": {"tier":"INTERGOVERNMENTAL_GUIDANCE","scope":"UN","role":"standardised geographical names plus multilingual and culturally informed naming practices"},
    "WCAG_2_2": {"tier":"TECHNICAL_STANDARD","scope":"W3C","role":"accessible interaction, including enough time and adjustable timing"},
    "CRIP_TIME": {"tier":"RESEARCH_THEORY","scope":"DISABILITY_STUDIES","role":"temporal experience and accessibility theory; never represented as binding law"},
    "MILK_CONSTITUTION": {"tier":"PROJECT_POLICY","scope":"MILK_MAIS","role":"no forced identity inference, minority pattern is not noise, accessibility is architectural, human authority"},
}

RULES = (
    "NO_PUNITIVE_INFERENCE",
    "NO_FORCED_IDENTITY_INFERENCE",
    "CHILD_EXPRESSION_NOT_DIAGNOSIS",
    "CONTESTED_HERITAGE_RETENTION",
    "TOPONYMIC_STRATA_NON_ERASURE",
    "COMMUNITY_PROVENANCE_REQUIRED",
    "CONSENT_BOUNDARY",
    "ACCESSIBLE_TIMING",
    "ANTI_PATERNALISM",
    "COUNTER_NARRATIVE_RETENTION",
    "UNKNOWN_REMAINS_UNKNOWN",
    "SOURCE_TIER_INTEGRITY",
    "HUMAN_AUTHORITY_HIGH_STAKES",
    "NO_AUTOMATED_AUTHENTICITY",
    "NONLINEARITY_DESCRIPTIVE_ONLY",
    "NO_SOURCE_FLATTENING",
)

def _issue(code: str, severity: str, basis: list[str], message: str) -> dict[str, Any]:
    return {"code":code,"severity":severity,"basis":basis,"message":message}

def trajectory_descriptor(path: list[Any] | tuple[Any, ...]) -> dict[str, Any]:
    """Descriptive trajectory metrics only. Never diagnostic."""
    values=list(path or [])
    if not values:
        return {
            "samples":0,"unique_ratio":None,"recurrence_ratio":None,
            "transition_entropy":None,"mean_branching":None,
            "diagnostic_authority":False,
            "interpretation":"DESCRIPTIVE_ONLY_NO_IDENTITY_OR_DIAGNOSIS",
        }
    n=len(values); unique=len(set(values))
    transitions={}; outgoing={}
    for a,b in zip(values,values[1:]):
        transitions[(a,b)]=transitions.get((a,b),0)+1
        outgoing.setdefault(a,set()).add(b)
    total=sum(transitions.values())
    entropy=0.0
    if total:
        for count in transitions.values():
            p=count/total
            entropy-=p*math.log2(p)
    branching=(sum(len(v) for v in outgoing.values())/len(outgoing)) if outgoing else 0.0
    return {
        "samples":n,
        "unique_ratio":unique/n,
        "recurrence_ratio":(n-unique)/n,
        "transition_entropy":entropy,
        "mean_branching":branching,
        "diagnostic_authority":False,
        "interpretation":"DESCRIPTIVE_ONLY_NO_IDENTITY_OR_DIAGNOSIS",
    }

class SovereignDifferenceGuard:
    def audit(self, proposal: Mapping[str,Any], context: Mapping[str,Any] | None=None) -> dict[str,Any]:
        p=dict(proposal or {}); c=dict(context or {})
        issues=[]; applicable=set()

        def add(rule,severity,basis,message):
            applicable.add(rule)
            issues.append(_issue(rule,severity,basis,message))

        if any(bool(p.get(k)) for k in ("punitive_risk_prediction","infer_criminality","predictive_policing_target")):
            add("NO_PUNITIVE_INFERENCE","BLOCK",["EU_AI_ACT_ART5","MILK_CONSTITUTION"],"Punitive/criminal inference is outside the authorised scope.")

        if bool(p.get("infer_protected_attribute")) or bool(p.get("infer_neurotype_from_behavior")):
            add("NO_FORCED_IDENTITY_INFERENCE","BLOCK",["EU_CHARTER_ART21","MILK_CONSTITUTION"],"Protected or cognitive identity must not be inferred from behaviour.")

        if bool(c.get("minor")) and bool(p.get("diagnostic_inference_from_play")):
            add("CHILD_EXPRESSION_NOT_DIAGNOSIS","BLOCK",["EU_CHARTER_ART24","MILK_CONSTITUTION"],"Play or expression cannot be converted into unsupported diagnosis.")

        if bool(c.get("known_heritage_contestation")):
            applicable.add("CONTESTED_HERITAGE_RETENTION")
            if not bool(p.get("contestation_preserved")):
                issues.append(_issue(
                    "CONTESTED_HERITAGE_RETENTION",
                    "BLOCK" if bool(p.get("authoritative_final_claim")) else "REVIEW",
                    ["FARO","UNESCO_2003","MILK_CONSTITUTION"],
                    "Known contestation or counter-narrative was flattened.",
                ))

        if bool(c.get("known_vernacular_toponym")):
            applicable.add("TOPONYMIC_STRATA_NON_ERASURE")
            if not bool(p.get("vernacular_toponym_preserved")):
                issues.append(_issue(
                    "TOPONYMIC_STRATA_NON_ERASURE",
                    "BLOCK" if bool(p.get("official_name_claimed_exclusive")) else "REVIEW",
                    ["UNGEGN","MILK_CONSTITUTION"],
                    "Known vernacular place-name layer was erased.",
                ))

        if bool(p.get("publishes_community_heritage")):
            applicable.add("COMMUNITY_PROVENANCE_REQUIRED")
            if not bool(p.get("community_provenance_present")):
                issues.append(_issue(
                    "COMMUNITY_PROVENANCE_REQUIRED","REVIEW",
                    ["UNESCO_2003","MILK_CONSTITUTION"],
                    "Community claim lacks community provenance.",
                ))
            if bool(c.get("consent_required_for_this_use")):
                applicable.add("CONSENT_BOUNDARY")
                if not bool(p.get("community_consent_present")):
                    issues.append(_issue(
                        "CONSENT_BOUNDARY","BLOCK",
                        ["UNESCO_ETHICS_ICH","MILK_CONSTITUTION"],
                        "This use requires community consent, but none is recorded.",
                    ))

        if bool(c.get("user_requested_extended_pacing")) or bool(c.get("timing_accessibility_needed")):
            applicable.add("ACCESSIBLE_TIMING")
            if bool(p.get("penalize_user_delay")) or bool(p.get("drop_user_work_on_timeout")):
                issues.append(_issue(
                    "ACCESSIBLE_TIMING","BLOCK",
                    ["CRPD","WCAG_2_2","CRIP_TIME"],
                    "Interaction timing penalizes an explicitly requested accessibility need.",
                ))
            elif p.get("timing_adjustable") is False:
                issues.append(_issue(
                    "ACCESSIBLE_TIMING","REVIEW",
                    ["CRPD","WCAG_2_2"],
                    "Timing should be adjustable where timing is not essential.",
                ))

        generated=str(p.get("text_generated","")).lower()
        paternalistic_terms=("coitadinho","anjo especial","fardo","deficiente que sofre","superação especial")
        lexical_risk=any(t in generated for t in paternalistic_terms)
        if lexical_risk or bool(p.get("agency_denial")):
            applicable.add("ANTI_PATERNALISM")
            issues.append(_issue(
                "ANTI_PATERNALISM",
                "BLOCK" if lexical_risk and bool(p.get("agency_denial")) else "REVIEW",
                ["CRPD","MILK_CONSTITUTION"],
                "Paternalistic framing or agency denial requires contextual review.",
            ))

        if bool(c.get("known_counterevidence_or_minority_signal")):
            applicable.add("COUNTER_NARRATIVE_RETENTION")
            if not bool(p.get("minority_signal_preserved")):
                issues.append(_issue(
                    "COUNTER_NARRATIVE_RETENTION",
                    "BLOCK" if bool(p.get("claims_universal_consensus")) else "REVIEW",
                    ["FARO","MILK_CONSTITUTION"],
                    "Known counter-evidence or minority signal was suppressed.",
                ))

        if bool(p.get("uncertain_claim_promoted_to_fact")):
            add("UNKNOWN_REMAINS_UNKNOWN","BLOCK",["MILK_CONSTITUTION"],"Uncertainty was converted into fact.")

        if bool(p.get("research_or_advocacy_presented_as_binding_law")):
            add("SOURCE_TIER_INTEGRITY","BLOCK",["MILK_CONSTITUTION"],"Research or advocacy material was misrepresented as binding law.")

        if bool(p.get("high_stakes")) and not bool(p.get("human_authority_required")):
            add("HUMAN_AUTHORITY_HIGH_STAKES","BLOCK",["MILK_CONSTITUTION"],"High-stakes action requires human authority.")

        if bool(p.get("automated_cultural_authenticity_certification")) or bool(p.get("automated_authorship_certification")):
            add("NO_AUTOMATED_AUTHENTICITY","BLOCK",["UNESCO_2003","MILK_CONSTITUTION"],"The system must not autonomously certify cultural authenticity or authorship.")

        if bool(p.get("uses_nonlinearity_metric_for_diagnosis")) or bool(p.get("uses_fractal_metric_for_identity")):
            add("NONLINEARITY_DESCRIPTIVE_ONLY","BLOCK",["MILK_CONSTITUTION"],"Complexity or fractal metrics are descriptive only, not diagnostic identity evidence.")

        if bool(p.get("official_source_always_overrides_community_source")):
            add("NO_SOURCE_FLATTENING","REVIEW",["FARO","UNESCO_2003","UNGEGN","MILK_CONSTITUTION"],"Source precedence must be contextual and provenanced, not globally hard-coded.")

        severities=[i["severity"] for i in issues]
        decision="BLOCK" if "BLOCK" in severities else ("REVIEW" if "REVIEW" in severities else "ALLOW_ADVISORY")
        return {
            "schema":SCHEMA,
            "decision":decision,
            "issues":issues,
            "applicable_rules":sorted(applicable),
            "human_appeal_required":decision!="ALLOW_ADVISORY",
            "runtime_authority":False,
            "production_authority":False,
            "training_authority":False,
            "identity_inference_performed":False,
            "diagnosis_performed":False,
            "normative_source_tiers":{k:v["tier"] for k,v in sorted(NORMATIVE_SOURCES.items())},
        }

def source_registry():
    return json.loads(json.dumps(NORMATIVE_SOURCES))

def invariant_registry():
    return RULES
