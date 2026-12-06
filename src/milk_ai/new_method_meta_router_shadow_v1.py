from __future__ import annotations

def install_runtime_bridge(RuntimeResearchBridge):
    marker="_milk_new_method_meta_router_shadow_v1"
    if getattr(RuntimeResearchBridge,marker,False):
        return

    original=RuntimeResearchBridge.contextualize_question

    def wrapped(self,question,*args,**kwargs):
        result=original(self,question,*args,**kwargs)

        try:
            council=getattr(self,"last_specialist_neural_council",None)
            canonical_state=getattr(self,"last_canonical_selection_exposure",None)

            if not isinstance(council,dict) or not isinstance(canonical_state,dict):
                raise RuntimeError("Council/canonical state unavailable")

            canonical=list(canonical_state.get("method_ids",[]) or [])
            outputs=dict(council.get("expert_outputs",{}) or {})

            core_top1=canonical[0] if canonical else None

            matching=[]
            for name,expert in outputs.items():
                if not isinstance(expert,dict):
                    continue

                if (
                    expert.get("active") is True
                    and expert.get("top1")==core_top1
                ):
                    matching.append((
                        float(expert.get("top1_margin",0.0) or 0.0),
                        str(name),
                        expert,
                    ))

            matching.sort(
                key=lambda x:(x[0],x[1]),
                reverse=True,
            )

            if matching:
                margin,name,expert=matching[0]
                route=name
                routed_top10=list(expert.get("top10",[]) or [])
            else:
                margin=0.0
                route="CORE"
                routed_top10=list(canonical[:10])

            new8=outputs.get("NEW_METHOD_8",{})
            new8_active=bool(
                isinstance(new8,dict)
                and new8.get("active") is True
            )

            self.last_new_method_meta_router_shadow={
                "schema":"milk.new_method_meta_router.shadow.v1",
                "route":route,
                "selected_margin":margin,
                "routed_top10":routed_top10,
                "core_top1":core_top1,
                "matching_experts":[x[1] for x in matching],
                "new_method_8_present":"NEW_METHOD_8" in outputs,
                "new_method_8_active":new8_active,
                "new_method_8_selected":route=="NEW_METHOD_8",
                "runtime_authority":False,
                "ranking_mutated":False,
                "shadow_only":True,
            }

        except Exception as exc:
            self.last_new_method_meta_router_shadow={
                "schema":"milk.new_method_meta_router.shadow.v1",
                "route":"CORE",
                "new_method_8_selected":False,
                "runtime_authority":False,
                "ranking_mutated":False,
                "safe_fallback":True,
                "error_type":type(exc).__name__,
            }

        return result

    RuntimeResearchBridge.contextualize_question=wrapped
    setattr(RuntimeResearchBridge,marker,True)
