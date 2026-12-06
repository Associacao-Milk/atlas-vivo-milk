"""Explicit MILK core operations over the existing non-closure ledger.

No query is recorded implicitly. Callers must explicitly declare an expression,
its source, and each later revision. This module adds methods without replacing
retrieval, synthesis, providers, or the original epistemic state machine.
"""

from __future__ import annotations

from hashlib import file_digest
from pathlib import Path
from typing import Any


def _load_for_revision(core: Any, claim_id: str, expected_revision: int):
    if type(expected_revision) is not int or expected_revision < 1:
        raise ValueError("expected_revision must be a positive integer")
    store = core.research_bridge.open_nonclosure_store_v1()
    loaded = store.load(claim_id)
    if loaded is None:
        raise KeyError("expression does not exist")
    claim, revision = loaded
    if revision != expected_revision:
        raise ValueError("revision conflict")
    return store, claim, revision


def _receipt(claim: Any, revision: int) -> dict[str, Any]:
    return {
        "claim_id": claim.claim_id,
        "revision": revision,
        "expression_kind": claim.expression_kind,
        "epistemic_state": claim.epistemic_state,
        "action_state": claim.action_state,
        "global_closure": False,
        "authority": "LOCAL_EXPLICIT_ONLY",
    }


def preserve_expression_v1(
    self: Any, *, claim_id: str, original_text: str, source_ref: str,
    expression_kind: str = "TEXT",
) -> dict[str, Any]:
    """Preserve a caller-declared expression; never infer silence from text."""
    claim = self.research_bridge.create_nonclosure_claim_v2(
        claim_id, original_text, source_ref, expression_kind=expression_kind
    )
    revision = self.research_bridge.open_nonclosure_store_v1().save(
        claim, expected_revision=0
    )
    return _receipt(claim, revision)


def preserve_image_path_v1(self: Any, *, claim_id: str, image_path: str | Path) -> dict[str, Any]:
    """Observe a local image and preserve its actual origin as an open expression.

    The image remains at its original path. No caption, identity, object, or
    cultural interpretation is invented by this operation.
    """
    path = Path(image_path).absolute()
    if not path.is_file():
        raise ValueError("image_path must be a regular local file")
    for component in (path, *path.parents):
        if component.exists() and (component.is_symlink() or getattr(component, "is_junction", lambda: False)()):
            raise ValueError("image_path cannot traverse a linked path")
    path = path.resolve(strict=True)
    if path.stat().st_size > 64_000_000:
        raise ValueError("image exceeds local byte limit")
    with path.open("rb") as handle:
        before = file_digest(handle, "sha256").hexdigest()
    bundle, observation = self.research_bridge.analyze_image_path(path, caption="")
    with path.open("rb") as handle:
        after = file_digest(handle, "sha256").hexdigest()
    if before != after or observation.get("sha256") != before:
        raise ValueError("image changed during observation")
    if (observation.get("semantic_claim") is not False
            or observation.get("identity_inference") is not False):
        raise ValueError("visual observation exceeded formal scope")
    source_ref = path.as_uri() + "#sha256=" + before
    receipt = preserve_expression_v1(
        self, claim_id=claim_id, original_text="", source_ref=source_ref,
        expression_kind="IMAGE",
    )
    return {
        **receipt,
        "source_ref": source_ref,
        "image_sha256": before,
        "visual_observation": observation,
        "visual_event_id": bundle.event_id,
    }


def load_expression_v1(self: Any, *, claim_id: str) -> dict[str, Any] | None:
    """Read the complete local expression and event chain on explicit request."""
    loaded = self.research_bridge.open_nonclosure_store_v1().load(claim_id)
    if loaded is None:
        return None
    claim, revision = loaded
    return {**_receipt(claim, revision), "snapshot": claim.snapshot()}


def add_expression_evidence_v1(
    self: Any, *, claim_id: str, expected_revision: int, polarity: str,
    source_ref: str, source_sha256: str, observation: str,
) -> dict[str, Any]:
    store, claim, revision = _load_for_revision(self, claim_id, expected_revision)
    claim.add_evidence(polarity, source_ref, source_sha256, observation)
    return _receipt(claim, store.save(claim, expected_revision=revision))


def close_expression_action_v1(
    self: Any, *, claim_id: str, expected_revision: int, scope: str,
    decision: str, reason: str, reviewer_ref: str,
) -> dict[str, Any]:
    """Record a local action decision, never a global truth judgment.

    reviewer_ref is a caller-supplied reference; this method does not authenticate
    or authorize that person. External execution remains outside this API.
    """
    store, claim, revision = _load_for_revision(self, claim_id, expected_revision)
    claim.close_action(scope=scope, decision=decision, reason=reason,
                       reviewer=reviewer_ref)
    return _receipt(claim, store.save(claim, expected_revision=revision))


def reopen_expression_action_v1(
    self: Any, *, claim_id: str, expected_revision: int,
    trigger: str, source_ref: str, reason: str,
) -> dict[str, Any]:
    store, claim, revision = _load_for_revision(self, claim_id, expected_revision)
    claim.reopen(trigger=trigger, source_ref=source_ref, reason=reason)
    return _receipt(claim, store.save(claim, expected_revision=revision))


def install_milk_core(core_class: type) -> dict[str, Any]:
    methods = {
        "preserve_expression_v1": preserve_expression_v1,
        "preserve_image_path_v1": preserve_image_path_v1,
        "load_expression_v1": load_expression_v1,
        "add_expression_evidence_v1": add_expression_evidence_v1,
        "close_expression_action_v1": close_expression_action_v1,
        "reopen_expression_action_v1": reopen_expression_action_v1,
    }
    existing = [name for name in methods if hasattr(core_class, name)]
    if existing:
        raise RuntimeError(f"existing MILK core interface must not be replaced: {existing}")
    for name, method in methods.items():
        setattr(core_class, name, method)
    return {"installed_interfaces": list(methods), "existing_methods_replaced": False}
