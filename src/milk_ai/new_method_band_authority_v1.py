from __future__ import annotations
import json, re

BEGIN="[MILK_RUNTIME_RANKING_BEGIN]"
END="[MILK_RUNTIME_RANKING_END]"

def _bounded(canonical,predicted):
    out=list(canonical)

    if not predicted or predicted not in out[:10]:
        return out,False

    p=out.index(predicted)

    if 1 <= p <= 4:
        a,b=1,5
    elif 5 <= p <= 9:
        a,b=5,10
    else:
        return out,False

    band=out[a:b]
    band.remove(predicted)
    band.insert(0,predicted)
    out[a:b]=band

    # Structural protection
    if out[0] != canonical[0]:
        return list(canonical),False
    if set(out[:5]) != set(canonical[:5]):
        return list(canonical),False
    if set(out[:10]) != set(canonical[:10]):
        return list(canonical),False
    if set(out) != set(canonical):
        return list(canonical),False
    if len(out) != len(canonical):
        return list(canonical),False

    return out,out!=canonical


def install_runtime_bridge(RuntimeResearchBridge):
    marker="_milk_new_method_band_authority_v1"
    if getattr(RuntimeResearchBridge,marker,False):
        return

    original=RuntimeResearchBridge.contextualize_question

    def wrapped(self,question,*args,**kwargs):
        result=original(self,question,*args,**kwargs)

        try:
            router=getattr(self,"last_new_method_meta_router_shadow",None)
            exposure=getattr(self,"last_canonical_selection_exposure",None)
            entry=getattr(self,"last_new_method_8_council_entry",None)

            if (
                not isinstance(router,dict)
                or not isinstance(exposure,dict)
                or not isinstance(entry,dict)
            ):
                raise RuntimeError("Required authority state unavailable")

            canonical=list(exposure.get("method_ids",[]) or [])
            predicted=entry.get("predicted_method")

            allowed=bool(
                router.get("route")=="NEW_METHOD_8"
                and router.get("new_method_8_selected") is True
                and entry.get("active") is True
                and entry.get("runtime_authority") is False
                and canonical
            )

            effective=list(canonical)
            changed=False

            if allowed:
                effective,changed=_bounded(canonical,predicted)

            authority=bool(allowed and changed)

            state={
                "schema":"milk.new_method_band_authority.v1",
                "route":"NEW_METHOD_8" if authority else "CORE",
                "predicted_method":predicted,
                "canonical_method_ids":canonical,
                "runtime_ranked_method_ids":effective,
                "top1_preserved":bool(not canonical or effective[0]==canonical[0]),
                "top5_membership_preserved":bool(set(effective[:5])==set(canonical[:5])),
                "top10_membership_preserved":bool(set(effective[:10])==set(canonical[:10])),
                "full_membership_preserved":bool(set(effective)==set(canonical)),
                "runtime_authority":authority,
                "authority_scope":"BAND_2_5_OR_6_10_ONLY",
            }

            self.last_new_method_band_authority=state

            if authority and isinstance(result,str):
                payload=json.dumps(
                    state,
                    ensure_ascii=False,
                    separators=(",",":"),
                )

                block=BEGIN+payload+END

                pattern=re.escape(BEGIN)+r".*?"+re.escape(END)

                if re.search(pattern,result,flags=re.S):
                    result=re.sub(pattern,block,result,count=1,flags=re.S)
                else:
                    result=result+"\n"+block

                # Final effective executive state.
                self.last_runtime_ranking_bus=state

        except Exception as exc:
            self.last_new_method_band_authority={
                "schema":"milk.new_method_band_authority.v1",
                "runtime_authority":False,
                "safe_fallback":True,
                "error_type":type(exc).__name__,
            }

        return result

    RuntimeResearchBridge.contextualize_question=wrapped
    setattr(RuntimeResearchBridge,marker,True)
