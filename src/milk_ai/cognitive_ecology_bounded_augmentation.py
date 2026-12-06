from __future__ import annotations

from types import MethodType


def _method_id(row):
    if not isinstance(row, dict):
        return ""
    return str(row.get("method_id", "") or "")


def _candidate_priority(ecology):
    """
    Build a bounded advisory priority map.

    Important:
    - does NOT introduce a method that the semantic selector rejected;
    - does NOT change graph;
    - does NOT train;
    - only prioritizes methods already present in selected.methods.
    """

    documented = (
        ecology.get("documented_context_candidates", [])
        if isinstance(ecology, dict)
        else []
    )

    neural = (
        ecology.get("neural_advisory_candidates", [])
        if isinstance(ecology, dict)
        else []
    )

    doc_rank = {
        _method_id(row): index
        for index, row in enumerate(documented)
        if _method_id(row)
    }

    neural_rank = {
        _method_id(row): index
        for index, row in enumerate(neural)
        if _method_id(row)
    }

    ids = set(doc_rank) | set(neural_rank)

    # _milk_relational_priority_v1
    relational_bonus = {}

    relational_rows = (
        ecology.get(
            "relational_evidence_candidates",
            [],
        )
        if isinstance(ecology, dict)
        else []
    )

    for edge in relational_rows:

        if not isinstance(edge, dict):
            continue

        source = str(
            edge.get("source", "") or ""
        )

        target = str(
            edge.get("target", "") or ""
        )

        support = float(
            edge.get(
                "observed_support_score",
                0.0,
            )
            or 0.0
        )

        if source:
            relational_bonus[source] = max(
                relational_bonus.get(
                    source,
                    0.0,
                ),
                support,
            )

        if target:
            relational_bonus[target] = max(
                relational_bonus.get(
                    target,
                    0.0,
                ),
                support,
            )

    # _milk_depth_priority_v1
    depth_bonus = {}

    depth_rows = (
        ecology.get(
            "depth_evidence_profiles",
            [],
        )
        if isinstance(ecology, dict)
        else []
    )

    for profile in depth_rows:

        if not isinstance(profile, dict):
            continue

        mid = str(
            profile.get(
                "method_id",
                "",
            )
            or ""
        )

        if not mid:
            continue

        evidence_count = len(
            profile.get(
                "evidence_tokens",
                [],
            )
            or []
        )

        selector_neighbor_count = len(
            profile.get(
                "selector_context_neighbors",
                [],
            )
            or []
        )

        coactivation = sum(
            int(
                row.get(
                    "count",
                    0,
                )
                or 0
            )
            for row in (
                profile.get(
                    "observed_coactivation_neighbors",
                    [],
                )
                or []
            )
            if isinstance(row, dict)
        )

        depth_bonus[mid] = (
            float(evidence_count)
            +
            0.5 * float(selector_neighbor_count)
            +
            min(
                float(coactivation),
                100.0,
            ) / 20.0
        )

    priority = {}

    for mid in ids:

        in_doc = mid in doc_rank
        in_neural = mid in neural_rank

        # Two independent advisory signals receive first priority.
        agreement = (
            2
            if in_doc and in_neural
            else 1
        )

        dr = doc_rank.get(mid, 999)
        nr = neural_rank.get(mid, 999)

        relation_support = float(
            relational_bonus.get(
                mid,
                0.0,
            )
        )

        depth_support = float(
            depth_bonus.get(
                mid,
                0.0,
            )
        )

        priority[mid] = (
            -agreement,
            -relation_support,
            -depth_support,
            min(dr, nr),
            dr,
            nr,
            mid,
        )

    return priority


def _install_cc_wrapper(cc, layer):
    if getattr(
        cc,
        "_milk_bounded_neural_selector_installed",
        False,
    ):
        cc._milk_bounded_neural_layer = layer
        return

    original = cc.context_for

    def bounded_context_for(
        self,
        query,
        *args,
        **kwargs,
    ):
        ctx = original(
            query,
            *args,
            **kwargs,
        )

        if not isinstance(ctx, dict):
            return ctx

        semantic = ctx.get(
            "semantic_selection"
        )

        if not isinstance(semantic, dict):
            return ctx

        selected_block = semantic.get(
            "selected"
        )

        if not isinstance(selected_block, dict):
            return ctx

        rows = selected_block.get(
            "methods"
        )

        if not isinstance(rows, list):
            return ctx

        # Preserve the exact original selection set.
        original_rows = list(rows)

        original_ids = [
            _method_id(row)
            for row in original_rows
        ]

        ecology = None

        if (
            getattr(
                self,
                "_milk_bounded_last_query",
                None,
            )
            == str(query)
        ):
            ecology = getattr(
                self,
                "_milk_bounded_last_ecology",
                None,
            )

        if not isinstance(ecology, dict):
            layer_now = getattr(
                self,
                "_milk_bounded_neural_layer",
                None,
            )

            if layer_now is not None:
                ecology = layer_now.context_for(
                    query,
                    research_bundle=None,
                )

        if not isinstance(ecology, dict):
            return ctx

        priority = _candidate_priority(
            ecology
        )

        supported = []

        for index, row in enumerate(
            original_rows
        ):
            mid = _method_id(row)

            if mid and mid in priority:
                supported.append(
                    (
                        priority[mid],
                        index,
                        row,
                    )
                )

        #
        # BOUNDED ACTION:
        # promote at most TWO methods already selected
        # by the canonical semantic selector.
        #
        supported.sort(
            key=lambda item: (
                item[0],
                item[1],
            )
        )

        promoted_rows = [
            item[2]
            for item in supported[:2]
        ]

        promoted_ids = {
            _method_id(row)
            for row in promoted_rows
        }

        if promoted_rows:
            reordered = (
                promoted_rows
                + [
                    row
                    for row in original_rows
                    if _method_id(row)
                    not in promoted_ids
                ]
            )
        else:
            reordered = original_rows

        #
        # Hard invariants:
        # same number of methods;
        # same method IDs;
        # no method insertion/deletion.
        #
        reordered_ids = [
            _method_id(row)
            for row in reordered
        ]

        if len(reordered) != len(original_rows):
            raise RuntimeError(
                "bounded augmentation changed selection cardinality"
            )

        if sorted(reordered_ids) != sorted(original_ids):
            raise RuntimeError(
                "bounded augmentation changed selection membership"
            )

        selected_block["methods"] = reordered

        ctx[
            "neural_relational_bounded_augmentation"
        ] = {
            "status": "ACTIVE",
            "mode": "PRIORITIZE_EXISTING_SELECTION_ONLY",
            "max_promotions": 2,
            "promoted_method_ids": [
                _method_id(row)
                for row in promoted_rows
            ],
            "selection_membership_changed": False,
            "graph_mutation": False,
            "automatic_learning": False,
        }

        return ctx

    cc.context_for = MethodType(
        bounded_context_for,
        cc,
    )

    cc._milk_bounded_neural_layer = layer

    cc._milk_bounded_neural_selector_installed = True


def install_runtime_bridge(RuntimeResearchBridge):

    marker = (
        "_milk_bounded_neural_selector_runtime_installed"
    )

    if getattr(
        RuntimeResearchBridge,
        marker,
        False,
    ):
        return

    original = RuntimeResearchBridge.contextualize_question

    def wrapped(
        self,
        question,
        *args,
        **kwargs,
    ):
        result = original(
            self,
            question,
            *args,
            **kwargs,
        )

        layer = getattr(
            self,
            "cognitive_ecology_neural_relational_max",
            None,
        )

        cc = getattr(
            self,
            "cognitive_control_first_class",
            None,
        )

        ecology = getattr(
            self,
            "last_cognitive_ecology_context",
            None,
        )

        if (
            layer is not None
            and cc is not None
        ):
            _install_cc_wrapper(
                cc,
                layer,
            )

            cc._milk_bounded_last_query = str(
                question
            )

            cc._milk_bounded_last_ecology = (
                ecology
                if isinstance(ecology, dict)
                else None
            )

            #
            # Execute the bounded selector immediately
            # so the current cognitive cycle also has
            # an augmented semantic context available.
            #
            bounded = cc.context_for(
                question
            )

            self.last_bounded_cognitive_context = (
                bounded
            )

            if isinstance(result, dict):
                result[
                    "bounded_cognitive_context"
                ] = bounded

        return result

    wrapped._milk_bounded_neural_selector_wrapper = True

    RuntimeResearchBridge.contextualize_question = (
        wrapped
    )

    setattr(
        RuntimeResearchBridge,
        marker,
        True,
    )