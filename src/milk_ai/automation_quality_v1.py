"""Canonical admission checks for improvements from MILK automations."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .automation_components.autonomous_learning_engine import IAMilkLearningEngine, SourceRef
from .automation_components.recovery_agent import build_object, iter_items
from .automation_components.title_hygiene_guard import walk
from .private_evidence_entrypoint_v1 import bridge_qualified
from .proof_door import verificar_contrato
from .model_routing import is_retired_model
from .retrieval_qualification_v1 import AUTOMATION_BASELINE_ROUTES, choose_strategy

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "config" / "generated" / "MILK_AUTOMATION_EVIDENCE.json"


def assess_recovery(source: Path, *, public_projection: Path | None = None) -> dict:
    """Validate a local recovery candidate and its proposed public projection."""
    records = [build_object(item, index) for index, item in enumerate(iter_items(source), 1)]
    # Check the real projection supplied by the caller. Source titles are internal.
    if public_projection is None:
        public_title_gate = "PROJECTION_REQUIRED_FOR_PUBLICATION"
    else:
        projection = json.loads(public_projection.read_text(encoding="utf-8-sig"))
        if not isinstance(projection, (dict, list)):
            raise ValueError("A public projection must be an object or array.")
        public_title_gate = "BLOCK" if walk(projection) else "PASS"
    return {
        "status": "HOLD" if not records or public_title_gate == "BLOCK" else "REVIEWABLE",
        "objects": len(records),
        "provenance_complete": bool(records) and all(r.provenance["immutable_tags"] for r in records),
        "public_title_gate": public_title_gate,
        "human_review_required": True,
        "publication_authorized": False,
    }


def report() -> dict:
    """Run isolated entry-point checks and report the last benchmark evidence."""
    with TemporaryDirectory() as directory:
        engine = IAMilkLearningEngine(Path(directory))
        source = SourceRef("fixture", "fixture", "fixture", "1", "MILK", "confidential", "validated")
        candidate = engine.candidate_from_processor(source, "relation", {"fixture": True}, "Mistral")
        try:
            engine.incorporate(candidate, human_validation="pending", confidence_basis="fixture")
        except PermissionError:
            learning_passed = not engine.memory_file.exists()
        else:
            learning_passed = False
    title_gate = bool(walk({"public_title": "DIAGNÓSTICO INTERNO"})) and not walk(
        {"source_title": "DIAGNÓSTICO INTERNO", "public_title": "Memória do lugar"}
    )
    route_gate = all(choose_strategy(category)["selected"] == baseline
                     for category, baseline in AUTOMATION_BASELINE_ROUTES.items())
    try:
        snapshot = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        replay = snapshot["routing_replay"]
        rows = snapshot["specialist_holdout"]
        evidence_gate = (
            snapshot["schema"] == "milk.automation.evidence.v1"
            and len(rows) == len({row["engine"] for row in rows}) > 0
            and set(replay["fixed_baseline_routes"]) == set(AUTOMATION_BASELINE_ROUTES)
            and replay["independent_validation"] is False
        )
        wave29 = {
            "engines": len(rows),
            "no_positives": [row["engine"] for row in rows if row["positives"] == 0],
            "f1_zero_with_positives": [row["engine"] for row in rows if row["positives"] > 0 and row["f1"] == 0],
            "source_sha256": snapshot["specialist_holdout_sha256"],
        }
    except (OSError, ValueError, TypeError, KeyError):
        evidence_gate = False
        wave29 = {"status": "EVIDENCE_UNAVAILABLE"}
    proof_door = verificar_contrato()
    private_bridge = bridge_qualified()
    try:
        mesh = json.loads((ROOT / "state" / "capability_mesh.json").read_text(encoding="utf-8-sig"))
        model_inventory_gate = all(not is_retired_model(row["id"]) for row in mesh["capabilities"])
    except (OSError, ValueError, TypeError, KeyError):
        model_inventory_gate = False
    return {
        "status": "PASS" if all((learning_passed, title_gate, route_gate, evidence_gate, model_inventory_gate, proof_door)) else "HOLD",
        "proof_door_contract": proof_door,
        "qualification_evidence_present": evidence_gate,
        "retired_model_inventory_gate": model_inventory_gate,
        "private_evidence_bridge_qualified": private_bridge,
        "routing_independently_validated": False,
        "learning_requires_validated_source_and_human_approval": learning_passed,
        "public_title_gate": title_gate,
        "retrieval_baseline_routes": dict(AUTOMATION_BASELINE_ROUTES),
        "retrieval_baseline_gate": route_gate,
        "specialist_holdout": wave29,
        "automatic_promotion": False,
    }
