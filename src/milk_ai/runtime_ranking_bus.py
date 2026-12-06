from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

PROOF = (
    ROOT
    / "models"
    / "pareto_band_authority_v1"
    / "PARETO_BAND_AUTHORITY_V1.json"
)


class ParetoBandAuthorityBus:

    schema = "milk.runtime_ranking_bus.v1"

    policy = (
        "TOP1_IMMUTABLE_"
        "TOP5_TOP10_MEMBERSHIP_PRESERVING"
    )

    def __init__(self):

        proof = json.loads(
            PROOF.read_text(
                encoding="utf-8-sig",
            )
        )

        if proof.get("accepted") is not True:
            raise RuntimeError(
                "Band Authority proof is not accepted."
            )

        if (
            proof.get("schema")
            !=
            "milk.pareto_band_authority.v1"
        ):
            raise RuntimeError(
                "Unexpected Band Authority proof schema."
            )

        if (
            proof.get("policy")
            !=
            "TOP1_IMMUTABLE_TOP5_TOP10_MEMBERSHIP_PRESERVING"
        ):
            raise RuntimeError(
                "Unexpected Band Authority proof policy."
            )

        self.proof = proof


    @staticmethod
    def _unique(values):

        result = []
        seen = set()

        for value in values or []:

            if value is None:
                continue

            value = str(value)

            if value in seen:
                continue

            seen.add(value)
            result.append(value)

        return result


    @classmethod
    def _rerank_band(
        cls,
        band,
        preference,
    ):

        original = list(band)

        if len(original) <= 1:
            return original

        allowed = set(original)

        preferred = [
            method_id
            for method_id in cls._unique(
                preference
            )
            if method_id in allowed
        ]

        preferred_set = set(
            preferred
        )

        return (
            preferred
            +
            [
                method_id
                for method_id in original
                if method_id
                not in preferred_set
            ]
        )


    def apply(
        self,
        canonical_method_ids,
        meta_router_state,
    ):

        canonical = self._unique(
            canonical_method_ids
        )

        base = {
            "schema":
                self.schema,

            "active":
                False,

            "authority_mode":
                "BOUNDED_BAND_AUTHORITY_V1",

            "validated_policy":
                self.policy,

            "runtime_authority":
                False,

            "ranking_changed":
                False,

            "canonical_membership_preserved":
                True,

            "top1_preserved":
                True,

            "top5_membership_preserved":
                True,

            "top10_membership_preserved":
                True,

            "positions_after_10_preserved":
                True,

            "route":
                None,

            "canonical_method_ids":
                list(canonical),

            "effective_ranked_method_ids":
                list(canonical),

            "reason":
                "CORE_FALLBACK",
        }

        if not canonical:

            base[
                "canonical_membership_preserved"
            ] = False

            base[
                "reason"
            ] = "CANONICAL_SELECTION_UNAVAILABLE"

            return base

        if not isinstance(
            meta_router_state,
            dict,
        ):

            base[
                "reason"
            ] = "META_ROUTER_STATE_UNAVAILABLE"

            return base

        if (
            meta_router_state.get(
                "active"
            )
            is not True
        ):

            base[
                "reason"
            ] = "META_ROUTER_INACTIVE"

            return base

        route = (
            meta_router_state.get(
                "route"
            )
            or
            "CORE"
        )

        preference = self._unique(
            meta_router_state.get(
                "shadow_routed_top10"
            )
            or
            []
        )

        base[
            "route"
        ] = route

        # CORE route means explicit safe fallback.
        if (
            route == "CORE"
            or
            not preference
        ):

            base[
                "active"
            ] = True

            base[
                "reason"
            ] = "CORE_ROUTE_NO_REORDER"

            return base

        effective = list(
            canonical
        )

        # ----------------------------------------------------
        # Band 1:
        # absolute top1 is immutable.
        # ----------------------------------------------------

        top1_before = (
            canonical[0]
        )

        # ----------------------------------------------------
        # Band 2-5:
        # membership cannot change.
        # ----------------------------------------------------

        if len(canonical) > 1:

            end = min(
                5,
                len(canonical),
            )

            effective[
                1:end
            ] = self._rerank_band(
                canonical[1:end],
                preference,
            )

        # ----------------------------------------------------
        # Band 6-10:
        # membership cannot change.
        # ----------------------------------------------------

        if len(canonical) > 5:

            end = min(
                10,
                len(canonical),
            )

            effective[
                5:end
            ] = self._rerank_band(
                canonical[5:end],
                preference,
            )

        # ----------------------------------------------------
        # Hard invariants
        # ----------------------------------------------------

        if effective[0] != top1_before:
            raise RuntimeError(
                "Top1 immutability invariant violated."
            )

        top5_n = min(
            5,
            len(canonical),
        )

        top10_n = min(
            10,
            len(canonical),
        )

        if (
            set(
                effective[:top5_n]
            )
            !=
            set(
                canonical[:top5_n]
            )
        ):
            raise RuntimeError(
                "Top5 membership invariant violated."
            )

        if (
            set(
                effective[:top10_n]
            )
            !=
            set(
                canonical[:top10_n]
            )
        ):
            raise RuntimeError(
                "Top10 membership invariant violated."
            )

        if (
            len(effective)
            !=
            len(canonical)
        ):
            raise RuntimeError(
                "Canonical cardinality invariant violated."
            )

        if (
            set(effective)
            !=
            set(canonical)
        ):
            raise RuntimeError(
                "Canonical membership invariant violated."
            )

        if (
            effective[10:]
            !=
            canonical[10:]
        ):
            raise RuntimeError(
                "Positions after top10 changed."
            )

        changed = (
            effective
            !=
            canonical
        )

        base.update({
            "active":
                True,

            "runtime_authority":
                bool(changed),

            "ranking_changed":
                bool(changed),

            "canonical_membership_preserved":
                True,

            "top1_preserved":
                True,

            "top5_membership_preserved":
                True,

            "top10_membership_preserved":
                True,

            "positions_after_10_preserved":
                True,

            "effective_ranked_method_ids":
                effective,

            "reason":
                (
                    "BOUNDED_BAND_RERANK_APPLIED"
                    if changed
                    else
                    "VALID_ROUTE_NO_IN_BAND_CHANGE"
                ),
        })

        return base


_BUS = None


def get_bus():

    global _BUS

    if _BUS is None:
        _BUS = ParetoBandAuthorityBus()

    return _BUS


def _extract_canonical(
    bridge,
):

    exposure = getattr(
        bridge,
        "last_canonical_selection_exposure",
        None,
    )

    if not isinstance(
        exposure,
        dict,
    ):
        return None, None

    if (
        exposure.get("status")
        !=
        "CONFIRMED_FROM_EXISTING_CONTEXT"
    ):
        return None, exposure.get(
            "source"
        )

    ids = exposure.get(
        "method_ids"
    )

    if not isinstance(
        ids,
        (list, tuple),
    ):
        return None, exposure.get(
            "source"
        )

    return (
        list(ids),
        exposure.get("source"),
    )


def install_runtime_bridge(
    RuntimeResearchBridge,
):

    marker = (
        "_milk_runtime_ranking_bus_v1"
    )

    if getattr(
        RuntimeResearchBridge,
        marker,
        False,
    ):
        return

    original = (
        RuntimeResearchBridge.contextualize_question
    )

    def wrapped(
        self,
        question,
        *args,
        **kwargs,
    ):

        # IMPORTANT:
        # every previously installed wrapper executes first.
        # Council and Meta-Router therefore already populated
        # their side-state before this code evaluates it.
        result = original(
            self,
            question,
            *args,
            **kwargs,
        )

        state = {
            "schema":
                "milk.runtime_ranking_bus.v1",

            "active":
                False,

            "runtime_authority":
                False,

            "ranking_changed":
                False,

            "reason":
                "NOT_EVALUATED",

            "canonical_execution_mutated":
                False,

            "selection_membership_changed":
                False,

            "graph_mutated":
                False,

            "core_weights_mutated":
                False,

            "external_action_executed":
                False,
        }

        try:

            canonical, source = (
                _extract_canonical(
                    self
                )
            )

            router = getattr(
                self,
                "last_pareto_meta_router_shadow",
                None,
            )

            state = (
                get_bus().apply(
                    canonical,
                    router,
                )
            )

            state[
                "canonical_selection_source"
            ] = source

            state[
                "canonical_execution_mutated"
            ] = False

            state[
                "selection_membership_changed"
            ] = False

            state[
                "graph_mutated"
            ] = False

            state[
                "core_weights_mutated"
            ] = False

            state[
                "external_action_executed"
            ] = False

        except Exception as exc:

            state = {
                "schema":
                    "milk.runtime_ranking_bus.v1",

                "active":
                    False,

                "runtime_authority":
                    False,

                "ranking_changed":
                    False,

                "core_fallback":
                    True,

                "reason":
                    (
                        "SAFE_FALLBACK:"
                        + type(exc).__name__
                        + ":"
                        + str(exc)
                    ),

                "canonical_execution_mutated":
                    False,

                "selection_membership_changed":
                    False,

                "graph_mutated":
                    False,

                "core_weights_mutated":
                    False,

                "external_action_executed":
                    False,
            }

        self.last_runtime_ranking_bus = (
            state
        )

        effective = state.get(
            "effective_ranked_method_ids"
        )

        # Only inject executable ranking context when
        # canonical selection is available and validated.
        if (
            isinstance(result, str)
            and
            isinstance(effective, list)
            and
            len(effective) > 0
            and
            state.get(
                "canonical_membership_preserved"
            )
            is True
        ):

            executable_context = {
                "schema":
                    "milk.runtime_ranking_context.v1",

                "authority":
                    (
                        "BOUNDED_BAND_AUTHORITY"
                        if state.get(
                            "runtime_authority"
                        )
                        else
                        "CORE_FALLBACK_OR_NO_CHANGE"
                    ),

                "instruction":
                    (
                        "Use effective_ranked_method_ids "
                        "as the priority order for the "
                        "already-selected canonical methods. "
                        "Do not add methods, remove methods, "
                        "or reinterpret this ordering as "
                        "documentary truth."
                    ),

                "route":
                    state.get(
                        "route"
                    ),

                "effective_ranked_method_ids":
                    effective,

                "top1_preserved":
                    state.get(
                        "top1_preserved"
                    ),

                "top5_membership_preserved":
                    state.get(
                        "top5_membership_preserved"
                    ),

                "top10_membership_preserved":
                    state.get(
                        "top10_membership_preserved"
                    ),

                "canonical_membership_preserved":
                    state.get(
                        "canonical_membership_preserved"
                    ),

                "canonical_execution_mutated":
                    False,

                "external_action_authorized":
                    False,
            }

            result = (
                result
                + "\n\n"
                + "[MILK_RUNTIME_RANKING_BEGIN]\n"
                + json.dumps(
                    executable_context,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                + "\n[MILK_RUNTIME_RANKING_END]"
            )

        return result

    wrapped._milk_runtime_ranking_bus_wrapper = (
        True
    )

    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )

# === MAIS PRIMACY SHADOW BRIDGE V18 ===
def mais_primacy_shadow_review_v18(event):
    """Optional MAIS shadow review. Default runtime behavior is unchanged."""
    from milk_ai.mais_runtime_activation_contract_v16 import enabled as _mais_enabled
    if not _mais_enabled():
        return {
            "decision": "BYPASS_DISABLED",
            "shadow_enabled": False,
            "production_authority": False
        }
    from milk_ai.mais_runtime_shadow_service_v16 import review as _mais_review
    return _mais_review(event)
# === END MAIS PRIMACY SHADOW BRIDGE V18 ===
