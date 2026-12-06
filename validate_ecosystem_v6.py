from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


EXPECTED_CORE = "c3b70218b577a117aa7933e79b9823a83a12727901fdd12f9106d20f554655c2"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    root = Path(os.environ["MILK_CANONICAL_ROOT"]).resolve()
    core = root / "models/cognitive_ecology_neural_relational_max/neural_advisor_v1.npz"
    before = sha256(core)

    import atlas_canonical_app as atlas
    import cdp_canonical_app as cdp
    import mais_canonical_app as mais
    import milk_canonical_app as milk

    bodger = milk.bodger_badger(milk.BodgerBadgerRequest(
        bodger_context={"domain": "MILK", "mode": "possibility"},
        badger_test_context={"domain": "MILK", "mode": "counterproof"},
        associations=[{"left": "animation", "right": "territorial_memory"}],
        counterevidence=[{"source_ref": "v6:self-test", "claim": "human verification remains required"}],
        rights=["human_review"],
        anomalies=["unknown production condition"],
        perturbations=["remove unsupported assumption"],
    ))
    grounded = milk.grounded_answer(milk.GroundedAnswerRequest(
        question="Que evidência existe?",
        contexts=[{"chunk_id": "self-test", "text": "evidência local"}],
        expression_state="SILENCE",
    ))
    mais_health = mais.health()
    difference = mais.difference_audit(mais.DifferenceRequest())
    envelope = cdp.build_envelope(cdp.BuildRequest(
        message_type="SELF_STATE_REPORT", sender="MILK", recipient="MAIS",
        payload={"state": "self-test"}, authority="ADVISORY",
    ))
    cdp_valid = cdp.verify_envelope(cdp.VerifyRequest(envelope=envelope))["valid"]
    atlas_health = atlas.health()
    constellation = atlas.constellation(atlas.ConstellationRequest(question="memória território ritual"))
    territorial = atlas.territorial()
    routes = {
        "MILK": sorted(route.path for route in milk.app.routes),
        "MAIS": sorted(route.path for route in mais.app.routes),
        "CDP": sorted(route.path for route in cdp.app.routes),
        "ATLAS": sorted(route.path for route in atlas.app.routes),
    }
    checks = {
        "core_sha": before == EXPECTED_CORE == sha256(core),
        "milk_identity": milk.root()["identity"]["MILK_not_MAIS"] is True,
        "m1ma_internal": milk.root()["identity"]["M1MA_internal"] is True,
        "bodger_badger_native_milk": bodger["architecture"] == "MILK_NATIVE"
            and len(bodger["result"]["badger"]) == 2,
        "local_provider_contract": grounded["status"] == "GROUNDED_RESULT",
        "mais_separate": mais.root()["identity"]["MAIS_not_MILK"] is True,
        "mais_extensions": mais_health["inventory"]["extension_imports_ok"] is True,
        "mais_difference_guard": difference["decision"] == "ALLOW_ADVISORY",
        "cdp_separate": cdp.root()["separate_from_milk"] is True,
        "cdp_tamper_evident": cdp_valid is True,
        "atlas_separate_domain": atlas.root()["separate_from_milk_institutional_domain"] is True,
        "atlas_visual_runtime": atlas_health["visual_engine"]["renderer"] == "NATIVE_WEBGL2",
        "atlas_constellation": len(constellation["nodes"]) > 0,
        "atlas_territorial": len(territorial["municipalities"]) == 307,
        "private_geometry_blocked": territorial["private_geometry_exposed"] is False,
        "knowledge_topics_present": atlas.coverage()["all_topics_present"] is True,
        "four_api_surfaces": all(len(value) >= 5 for value in routes.values()),
    }
    result = {
        "schema": "milk.mais.cdp.atlas.ecosystem.validation.v6",
        "status": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
        "routes": routes,
        "facts": {
            "atlas_nodes": atlas_health["visual_engine"]["territorial_nodes"],
            "atlas_edges": atlas_health["visual_engine"]["territorial_edges"],
            "atlas_municipalities": len(territorial["municipalities"]),
            "mais_module_inventory": mais_health["inventory"],
            "knowledge_coverage": atlas.coverage(),
        },
        "training": False,
        "reindexing": False,
        "publication": False,
        "deploy_ptservidor": False,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
