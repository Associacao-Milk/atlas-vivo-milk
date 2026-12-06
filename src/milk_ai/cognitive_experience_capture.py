
from __future__ import annotations
from milk_ai.governed_memory_write_v2 import govern_payload as _milk_govern_payload_v2

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


_SCHEMA = "milk.high_value_cognitive_experience.v1"


def _method_ids(rows):

    result = []

    for row in rows or []:

        if isinstance(row, str):

            if row:
                result.append(row)

            continue

        if not isinstance(row, dict):
            continue

        for key in (
            "method_id",
            "id",
        ):

            value = row.get(key)

            if isinstance(value, str) and value:
                result.append(value)
                break

    return result


def _unique(values):

    seen = set()
    result = []

    for value in values:

        value = str(value)

        if not value:
            continue

        if value in seen:
            continue

        seen.add(value)
        result.append(value)

    return result


def _capture_path(root):

    override = os.environ.get(
        "MILK_EXPERIENCE_CAPTURE_PATH"
    )

    if override:
        return Path(override)

    return (
        Path(root)
        / "_MILK_LEARNING"
        / "experience_capture"
        / "high_value_experiences.jsonl"
    )


def _load_known_ids(path):

    known = set()

    if not path.exists():
        return known

    try:

        with path.open(
            "r",
            encoding="utf-8",
        ) as f:

            for line in f:

                line = line.strip()

                if not line:
                    continue

                try:
                    row = json.loads(line)
                except Exception:
                    continue

                event_id = row.get(
                    "event_id"
                )

                if event_id:
                    known.add(
                        str(event_id)
                    )

    except Exception:
        pass

    return known


def capture(
    runtime,
    question,
):

    question = str(
        question or ""
    ).strip()

    if len(question) < 12:
        return {
            "captured": False,
            "reason": "QUESTION_TOO_SHORT",
        }


    ecology = getattr(
        runtime,
        "last_cognitive_ecology_context",
        None,
    )

    if not isinstance(
        ecology,
        dict,
    ):
        return {
            "captured": False,
            "reason": "NO_ECOLOGY_CONTEXT",
        }


    documented = _unique(
        _method_ids(
            ecology.get(
                "documented_context_candidates",
                [],
            )
        )
    )

    neural = _unique(
        _method_ids(
            ecology.get(
                "neural_advisory_candidates",
                [],
            )
        )
    )

    depth_rows = (
        ecology.get(
            "depth_evidence_profiles",
            [],
        )
        or []
    )

    relational_rows = (
        ecology.get(
            "relational_evidence_candidates",
            [],
        )
        or []
    )


    control = {}

    cc = getattr(
        runtime,
        "cognitive_control_first_class",
        None,
    )

    if cc is not None:

        try:
            value = cc.context_for(
                question
            )

            if isinstance(
                value,
                dict,
            ):
                control = value

        except Exception:
            control = {}


    augmentation = control.get(
        "neural_relational_bounded_augmentation",
        {},
    )

    if not isinstance(
        augmentation,
        dict,
    ):
        augmentation = {}


    promoted = _unique(
        augmentation.get(
            "promoted_method_ids",
            [],
        )
        or []
    )


    doc_set = set(documented)
    neural_set = set(neural)

    disagreement = bool(
        doc_set.symmetric_difference(
            neural_set
        )
    )


    depth_count = len(
        depth_rows
    )

    relational_count = len(
        relational_rows
    )


    score = 0

    reasons = []


    if promoted:

        score += 2

        reasons.append(
            "BOUNDED_PROMOTION"
        )


    if depth_count > 0:

        score += 1

        reasons.append(
            "DEPTH_EVIDENCE"
        )


    if relational_count > 0:

        score += 1

        reasons.append(
            "RELATIONAL_EVIDENCE"
        )


    if disagreement:

        score += 1

        reasons.append(
            "DOCUMENTED_NEURAL_DIVERGENCE"
        )


    if (
        documented
        and neural
    ):

        score += 1

        reasons.append(
            "MULTI_SIGNAL_CONTEXT"
        )


    #
    # Strict capture threshold.
    # Low-information ordinary interactions are ignored.
    #
    if score < 3:

        return {
            "captured": False,
            "score": score,
            "reason": "BELOW_CAPTURE_THRESHOLD",
        }


    identity_payload = {
        "question":
            question,

        "documented":
            documented,

        "neural":
            neural,

        "promoted":
            promoted,

        "depth_count":
            depth_count,

        "relational_count":
            relational_count,
    }


    event_id = hashlib.sha256(
        json.dumps(
            identity_payload,
            ensure_ascii=False,
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


    root = getattr(
        runtime,
        "root",
        None,
    )

    if root is None:
        root = getattr(
            runtime,
            "state_root",
            None,
        )

    if root is None:
        root = (
            Path(__file__)
            .resolve()
            .parents[2]
        )


    path = _capture_path(
        root
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )


    known = _load_known_ids(
        path
    )

    if event_id in known:

        return {
            "captured": False,
            "score": score,
            "reason": "DUPLICATE",
            "event_id": event_id,
        }


    event = {
        "schema":
            _SCHEMA,

        "event_id":
            event_id,

        "timestamp":
            datetime.now().isoformat(),

        "question":
            question,

        "capture_score":
            score,

        "capture_reasons":
            reasons,

        "documented_candidates":
            documented,

        "neural_candidates":
            neural,

        "promoted_methods":
            promoted,

        "depth_profiles_in_context":
            depth_count,

        "relational_candidates_in_context":
            relational_count,

        "documented_neural_divergence":
            disagreement,

        "selection_membership_changed":
            augmentation.get(
                "selection_membership_changed"
            ),

        "authority":
            "OBSERVED_RUNTIME_EXPERIENCE",

        "automatic_training":
            False,

        "automatic_graph_mutation":
            False,

        "automatic_canonical_promotion":
            False,
    }


    with path.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as f:

        _milk_ok_v2, event, _milk_mem_meta_v2 = _milk_govern_payload_v2(event, 'CAPTURE', 'OBSERVED')
        if not _milk_ok_v2:
            return None
        f.write(
            json.dumps(
                event,
                ensure_ascii=False,
            )
        )

        f.write("\n")


    return {
        "captured": True,
        "score": score,
        "event_id": event_id,
        "path": str(path),
    }


def install_runtime_bridge(
    runtime_bridge_cls,
):

    if getattr(
        runtime_bridge_cls,
        "_milk_high_value_capture_v1",
        False,
    ):
        return


    original = (
        runtime_bridge_cls.contextualize_question
    )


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

        try:

            capture_result = capture(
                self,
                question,
            )

        except Exception as exc:

            capture_result = {
                "captured": False,
                "reason":
                    "CAPTURE_ERROR:"
                    + type(exc).__name__,
            }


        self.last_high_value_experience_capture = (
            capture_result
        )

        return result


    runtime_bridge_cls.contextualize_question = (
        wrapped
    )

    runtime_bridge_cls._milk_high_value_capture_v1 = True
