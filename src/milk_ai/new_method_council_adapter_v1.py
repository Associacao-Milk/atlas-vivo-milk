from __future__ import annotations

def _bounded_proposal(canonical, predicted):
    out=list(canonical)
    if not predicted or predicted not in out[:10]:
        return out[:10]

    p=out.index(predicted)

    if 1 <= p <= 4:
        a,b=1,5
    elif 5 <= p <= 9:
        a,b=5,10
    else:
        return out[:10]

    band=out[a:b]
    band.remove(predicted)
    band.insert(0,predicted)
    out[a:b]=band

    return out[:10]


def install_runtime_bridge(RuntimeResearchBridge):
    marker="_milk_new_method_council_adapter_v1"

    if getattr(RuntimeResearchBridge,marker,False):
        return

    original=RuntimeResearchBridge.contextualize_question

    def wrapped(self,question,*args,**kwargs):
        result=original(self,question,*args,**kwargs)

        try:
            shadow=getattr(
                self,
                "last_new_method_domain_specialist_shadow",
                None,
            )

            council=getattr(
                self,
                "last_specialist_neural_council",
                None,
            )

            exposure=getattr(
                self,
                "last_canonical_selection_exposure",
                None,
            )

            if (
                isinstance(shadow,dict)
                and isinstance(council,dict)
                and isinstance(exposure,dict)
            ):
                canonical=list(
                    exposure.get("method_ids",[]) or []
                )

                if canonical:
                    predicted=shadow.get("predicted_method")
                    proposed=_bounded_proposal(
                        canonical,
                        predicted,
                    )

                    score=float(
                        shadow.get("domain_score",0.0) or 0.0
                    )

                    threshold=float(
                        shadow.get("domain_threshold",1.0) or 1.0
                    )

                    active=bool(
                        shadow.get("active") is True
                    )

                    expert={
                        "schema":
                            "milk.specialist_council.new_method_8.v1",

                        "active":
                            active,

                        "top1":
                            canonical[0],

                        "top10":
                            proposed,

                        "top1_margin":
                            max(0.0,score-threshold),

                        "predicted_method":
                            predicted,

                        "gate_type":
                            "DOMAIN_GATE_V1_PLUS_CANONICAL_BAND",

                        "gate_evidence":{
                            "domain_score":score,
                            "threshold":threshold,
                            "domain_gate_pass":
                                bool(shadow.get("domain_gate_pass")),
                            "band_eligible":
                                bool(shadow.get("band_eligible")),
                            "canonical_position":
                                shadow.get(
                                    "predicted_method_canonical_position"
                                ),
                        },

                        "validated_by":
                            "DOMAIN_GATE_PROOF_V1",

                        "runtime_authority":
                            False,

                        "shadow_only":
                            True,
                    }

                    outputs=dict(
                        council.get("expert_outputs",{}) or {}
                    )
                    outputs["NEW_METHOD_8"]=expert
                    council["expert_outputs"]=outputs

                    active_experts=list(
                        council.get("active_experts",[]) or []
                    )

                    active_experts=[
                        x for x in active_experts
                        if x != "NEW_METHOD_8"
                    ]

                    if active:
                        active_experts.append("NEW_METHOD_8")

                    council["active_experts"]=active_experts
                    council["new_method_8_integrated"]=True

                    self.last_specialist_neural_council=council
                    self.last_new_method_8_council_entry=expert

        except Exception as exc:
            self.last_new_method_8_council_entry={
                "active":False,
                "runtime_authority":False,
                "safe_fallback":True,
                "error_type":type(exc).__name__,
            }

        return result

    RuntimeResearchBridge.contextualize_question=wrapped
    setattr(RuntimeResearchBridge,marker,True)
