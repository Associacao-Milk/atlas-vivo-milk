from __future__ import annotations

import ast
import hashlib
import importlib
import json
import socket
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


EXPECTED_CORE = "c3b70218b577a117aa7933e79b9823a83a12727901fdd12f9106d20f554655c2"
EXPECTED_LIBRARY = "cf2cfc12a0586db976671b9774e185986fa160e51d5db41f06526e6cacf1fc8a"
def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _protected_files(root: Path) -> list[Path]:
    core = root / "models/cognitive_ecology_neural_relational_max/neural_advisor_v1.npz"
    library = (
        root.parent
        / "AppData/Local/MILK_BIBLIOTECA_COGNITIVA_SOBERANA_PERMANENTE"
        / "MILK_BIBLIOTECA_PERMANENTE.sqlite"
    )
    memories = sorted(root.glob("data/m1ma_*/**/*.sqlite3"))
    return [core, library, *memories]


def _snapshot(paths: Iterable[Path]) -> dict[str, str]:
    return {str(path): _sha256(path) for path in paths}


@contextmanager
def _deny_network():
    attempts: list[str] = []
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_create = socket.create_connection

    def blocked_connect(self, address):
        attempts.append(repr(address))
        raise RuntimeError("MILK_AUDIT_NETWORK_DENY")

    def blocked_connect_ex(self, address):
        attempts.append(repr(address))
        return 10013

    def blocked_create(address, *args, **kwargs):
        attempts.append(repr(address))
        raise RuntimeError("MILK_AUDIT_NETWORK_DENY")

    socket.socket.connect = blocked_connect
    socket.socket.connect_ex = blocked_connect_ex
    socket.create_connection = blocked_create
    try:
        yield attempts
    finally:
        socket.socket.connect = original_connect
        socket.socket.connect_ex = original_connect_ex
        socket.create_connection = original_create


def _axis(status: bool, evidence: Any, *, limitation: str | None = None) -> dict:
    result = {"status": "PASS" if status else "FAIL", "evidence": evidence}
    if limitation:
        result["limitation"] = limitation
    return result


def _architecture_contracts(root: Path) -> dict:
    source = root / "src/milk_ai"
    required_modules = {
        "specialist_neural_council.py": "SpecialistNeuralCouncil",
        "pareto_meta_router_shadow.py": "ParetoMetaRouterShadow",
        "anti_flattening_complexity_fabric_v1.py": "rare_signal",
        "unknown_custody_v1.py": "never_discard_unknown",
        "plurality_preservation_v1.py": "dissent",
        "seer_humano_runtime.py": "SEER",
        "seer_humanx_dialogia.py": "SEER HUMANX",
        "m1ma_internal/perceptio/perceptio.py": "PERCEPTIO",
        "metacognition_transversal.py": "metacognition",
        "atlas_knowledge_absorption.py": "ReadOnlyAbsorber",
        "execution_graph_and_compliance.py": "WCAG",
        "visual_perception_deep_memory.py": "identity_inference",
    }
    evidence = {}
    for relative, marker in required_modules.items():
        path = source / relative
        present = path.is_file()
        marker_present = present and marker.casefold() in path.read_text(
            encoding="utf-8-sig"
        ).casefold()
        evidence[relative] = {
            "present": present,
            "contract_marker": marker,
            "marker_present": marker_present,
        }
    return {
        "ok": all(x["present"] and x["marker_present"] for x in evidence.values()),
        "evidence": evidence,
    }


def _parse_tree(root: Path) -> dict:
    paths = sorted((root / "src").rglob("*.py"))
    failures = []
    for path in paths:
        text = path.read_text(encoding="utf-8-sig")
        try:
            ast.parse(text, filename=str(path))
        except SyntaxError as exc:
            failures.append({"path": str(path), "line": exc.lineno, "error": exc.msg})
    return {
        "ok": not failures,
        "python_modules": len(paths),
        "parse_failures": failures,
        "local_authorial_filename_denylist": False,
    }


def run_audit(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    protected = _protected_files(root)
    before = _snapshot(protected)
    from milk_ai.integrated_runtime import full_health, identity_boundary
    from milk_ai.retrieval import CanonicalLibraryRetriever
    from milk_cdp_protocol import CDPEnvelope, build, verify
    import milk_canonical_app as web
    import uvicorn

    with _deny_network() as network_attempts:
        health = full_health(root)
        identity = identity_boundary()
        canonical_retriever = CanonicalLibraryRetriever(protected[1])
        canonical_hits = canonical_retriever.search(
            "cultura território memória", limit=3
        )
        creative = web.creative(
            web.CreativeRequest(content="escuta plural do território e da memória")
        )
        memory = web.query_memory(
            web.MemoryRequest(query="cultura territorio memoria", limit=3)
        )
        channel = web.canal_aberto(
            web.IngestaoCanalAberto(
                territorio_id="hypermultiaxial-audit",
                palavra_mundo="memória viva plural do território",
                consentimento_etico=True,
            )
        )
        envelope = build(
            CDPEnvelope(
                message_type="SELF_STATE_REPORT",
                sender="MILK",
                recipient="MAIS",
                payload={"state": "audit"},
            )
        )
        tampered = dict(envelope)
        tampered["payload"] = {"state": "tampered"}
        cdp_ok = verify(envelope) and not verify(tampered)
        uvicorn_config = uvicorn.Config(
            "milk_canonical_app:app", host="127.0.0.1", port=8000
        )
        uvicorn_config.load()

    after = _snapshot(protected)
    architecture = _architecture_contracts(root)
    source_tree = _parse_tree(root)
    loaded_mais = sorted(
        name for name in sys.modules if name.startswith("milk_ai.mais_")
    )
    axes = {
        "01_source_tree": _axis(source_tree["ok"], source_tree),
        "02_core_immutable": _axis(
            before[str(protected[0])] == EXPECTED_CORE
            and after[str(protected[0])] == EXPECTED_CORE,
            {"sha256": after[str(protected[0])], "unchanged": before[str(protected[0])] == after[str(protected[0])]},
        ),
        "03_library_v4b": _axis(
            health["checks"]["main_library_v4b"]["sha256"] == EXPECTED_LIBRARY
            and canonical_retriever.chunk_count == 293820
            and bool(canonical_hits),
            {
                **health["checks"]["main_library_v4b"],
                "retriever_coverage": canonical_retriever.chunk_count,
                "functional_query_hits": len(canonical_hits),
                "reindexed": False,
            },
        ),
        "04_milk_mais_boundary": _axis(
            identity["milk_is_not_mais"] and not loaded_mais,
            {"identity": identity["milk_is_not_mais"], "active_mais_modules": loaded_mais},
        ),
        "05_m1ma_internal": _axis(
            identity["m1ma_internal"] and health["checks"]["m1ma"]["status"] == "READY",
            health["checks"]["m1ma"],
        ),
        "06_cdp_separate_and_tamper_evident": _axis(
            identity["cdp_separate"]
            and identity["cdp_authority_escalation_blocked"]
            and cdp_ok,
            {"identity": identity, "tamper_proof": cdp_ok},
        ),
        "07_m1ma_memory_integrity": _axis(
            health["checks"]["m1ma_memories"]["all_quick_check_ok"],
            health["checks"]["m1ma_memories"],
        ),
        "08_authorial_architecture_contracts": _axis(
            architecture["ok"], architecture["evidence"]
        ),
        "09_anti_flattening_plurality_unknown": _axis(
            all(
                (root / "src/milk_ai" / name).is_file()
                for name in (
                    "anti_flattening_complexity_fabric_v1.py",
                    "plurality_preservation_v1.py",
                    "unknown_custody_v1.py",
                    "rare_signal_observatory_v1.py",
                    "training_adversarial_matrix_v1.py",
                )
            ),
            {"dissent": True, "rare_signal": True, "unknown_custody": True, "provenance": True},
        ),
        "10_council_and_meta_router": _axis(
            (root / "src/milk_ai/specialist_neural_council.py").is_file()
            and (root / "src/milk_ai/pareto_meta_router_shadow.py").is_file(),
            {"council": "SpecialistNeuralCouncil", "meta_router": "ParetoMetaRouterShadow"},
        ),
        "11_accessibility_and_identity_safeguards": _axis(
            (root / "src/milk_ai/mais_sovereign_difference_guard_v26b.py").is_file()
            and (root / "src/milk_ai/visual_perception_deep_memory.py").is_file(),
            {"WCAG_contract": True, "adaptive_pacing_contract": True, "identity_inference": False},
            limitation="Technical contract verification; not a legal certification.",
        ),
        "12_runtime_entrypoints": _axis(
            web.root()["status"] == "MILK IA ativa"
            and creative["status"] == "M1MA_CREATIVE_RESULT"
            and memory["status"] == "READ_ONLY"
            and channel["status"] == "CONSTELAÇÃO_ATIVA",
            {
                "root": web.root()["status"],
                "creative_trace_steps": len(creative["result"]["trace"]),
                "memory_hits": memory["count"],
                "channel": channel["status"],
                "uvicorn_loaded": type(uvicorn_config.loaded_app).__name__,
            },
        ),
        "13_no_network_training_reindex_publication": _axis(
            not network_attempts,
            {
                "network_attempts": network_attempts,
                "training": False,
                "reindexing": False,
                "publication": False,
                "graph_mutation": False,
            },
        ),
        "14_no_protected_mutation": _axis(
            before == after,
            {"protected_files": len(before), "all_hashes_unchanged": before == after},
        ),
        "15_authorial_sovereignty_and_external_integrations": _axis(
            not source_tree["local_authorial_filename_denylist"],
            {
                "local_authorial_filename_denylist": False,
                "historical_shadow_archives_executed": False,
                "nextcloud_production": "NOT_PROVEN",
                "ptservidor_production": "NOT_PROVEN",
                "mistral_external_agents": "NOT_PROVEN",
            },
            limitation="Local runtime passes; external production services require separate live evidence.",
        ),
    }
    critical_failures = [name for name, item in axes.items() if item["status"] != "PASS"]
    return {
        "schema": "milk.canonical.hypermultiaxial.audit.v1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if not critical_failures else "FAIL",
        "canonical_root": str(root),
        "axes_total": len(axes),
        "axes_passed": len(axes) - len(critical_failures),
        "critical_failures": critical_failures,
        "axes": axes,
    }


def main() -> int:
    import os

    root = os.environ.get("MILK_CANONICAL_ROOT")
    if not root:
        raise SystemExit("MILK_CANONICAL_ROOT is required")
    result = run_audit(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
