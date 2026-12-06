from __future__ import annotations

import hashlib
import importlib
import inspect
import os
import sqlite3
import ast
from pathlib import Path
from typing import Any

from . import atlas_knowledge_absorption
from . import m1ma_ductility_runtime
from . import metacognition_transversal
from . import seer_coauthorial_fabric
from . import seer_humano_runtime
from . import seer_humanx_dialogia
from milk_cdp_protocol import CDPEnvelope, build as build_cdp, verify as verify_cdp
from .m1ma_internal.creative_kernel.creative_act import M1MACreativeKernel
from .m1ma_internal.creative_kernel.contracts import CreativeInput
from .m1ma_internal.memory_query import query_memory
from .m1ma_internal.perceptio.perceptio import validate_perceptio
from .m1ma_internal.territorial.territorial_reader_adapter import (
    EvidenceSpan,
    governed_candidate,
)


CORE_RELATIVE_PATH = Path(
    "models/cognitive_ecology_neural_relational_max/neural_advisor_v1.npz"
)
EXPECTED_CORE_SHA256 = (
    "c3b70218b577a117aa7933e79b9823a83a12727901fdd12f9106d20f554655c2"
)
EXPECTED_MAIN_LIBRARY_SHA256 = (
    "cf2cfc12a0586db976671b9774e185986fa160e51d5db41f06526e6cacf1fc8a"
)
MAIN_LIBRARY = Path(
    "AppData/Local/MILK_BIBLIOTECA_COGNITIVA_SOBERANA_PERMANENTE/"
    "MILK_BIBLIOTECA_PERMANENTE.sqlite"
)
def identity_boundary() -> dict[str, Any]:
    """Prove the three canonical identity boundaries from loaded code paths."""
    milk_dir = Path(__file__).resolve().parent
    m1ma_dir = Path(inspect.getfile(M1MACreativeKernel)).resolve().parent
    cdp_file = Path(inspect.getfile(CDPEnvelope)).resolve()
    runtime_source = Path(__file__).read_text(encoding="utf-8-sig")
    runtime_tree = ast.parse(runtime_source, filename=str(__file__))
    active_mais_imports = [
        node.module
        for node in ast.walk(runtime_tree)
        if isinstance(node, ast.ImportFrom)
        and node.level > 0
        and str(node.module or "").startswith("mais_")
    ]

    milk_is_not_mais = __package__ == "milk_ai" and not active_mais_imports
    m1ma_internal = m1ma_dir.is_relative_to(milk_dir / "m1ma_internal")
    cdp_separate = (
        cdp_file.parent.name == "milk_cdp_protocol"
        and not cdp_file.is_relative_to(milk_dir)
    )
    if not (milk_is_not_mais and m1ma_internal and cdp_separate):
        raise RuntimeError(
            "CANONICAL_IDENTITY_BOUNDARY_FAILED:"
            f"MILK={milk_is_not_mais}:M1MA={m1ma_internal}:CDP={cdp_separate}"
        )
    try:
        build_cdp(
            CDPEnvelope(
                message_type="SELF_STATE_REPORT",
                sender="MILK",
                recipient="MAIS",
                payload={},
                authority="EXECUTE",
            )
        )
    except ValueError:
        escalation_blocked = True
    else:
        escalation_blocked = False
    if not escalation_blocked:
        raise RuntimeError("CDP_AUTHORITY_ESCALATION_NOT_BLOCKED")
    return {
        "status": "READY",
        "milk_is_not_mais": milk_is_not_mais,
        "m1ma_internal": m1ma_internal,
        "cdp_separate": cdp_separate,
        "cdp_authority_escalation_blocked": escalation_blocked,
        "m1ma_module": M1MACreativeKernel.__module__,
        "cdp_module": CDPEnvelope.__module__,
    }


def canonical_root(package_file: str | Path | None = None) -> Path:
    configured = os.environ.get("MILK_CANONICAL_ROOT", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    source = Path(package_file or __file__).resolve()
    return source.parents[2]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _check_m1ma_package() -> dict[str, Any]:
    modules = (
        "authorial_critic",
        "contracts",
        "counterpoint",
        "creative_act",
        "dopafania",
        "epiphany",
        "genesis",
        "listening",
        "memory",
        "noema",
        "resonance",
        "safety",
        "suspension",
        "temporal",
        "utils",
    )
    imported = []
    for name in modules:
        importlib.import_module(f"{__package__}.m1ma_internal.creative_kernel.{name}")
        imported.append(name)
    creative = M1MACreativeKernel().creative_act(
        CreativeInput(
            content="escuta territorial plural",
            context={"participant_agency": 1.0, "prior_explanation": 0.0},
        )
    )
    perceptio = validate_perceptio(
        {
            "axis": "clareza_mental",
            "layer": "invisible",
            "withdrawal_supported": True,
        }
    )
    territorial = governed_candidate(
        "candidate",
        "canonical health proof",
        [EvidenceSpan("health", 0, 1, "runtime validation")],
    )
    if not creative.input_fingerprint or not perceptio.ok:
        raise RuntimeError("M1MA_FUNCTIONAL_PROOF_FAILED")
    if not territorial.human_review_required:
        raise RuntimeError("M1MA_TERRITORIAL_GOVERNANCE_FAILED")
    return {
        "status": "READY",
        "internal_to_milk": True,
        "runtime_class": M1MACreativeKernel.__name__,
        "creative_kernel": {
            "modules": imported,
            "functional_proof": True,
            "trace_steps": len(creative.trace),
        },
        "perceptio": {
            "functional_proof": True,
            "decision": perceptio.decision.value,
        },
        "territorial": {
            "functional_proof": True,
            "human_review_required": territorial.human_review_required,
        },
        "memory_query": {
            "interface_loaded": callable(query_memory.connect)
            and callable(query_memory.search),
        },
    }


def _check_m1ma_databases(canonical_root: Path) -> dict[str, Any]:
    databases = sorted(canonical_root.glob("data/m1ma_*/**/*.sqlite3"))
    if not databases:
        raise RuntimeError("M1MA_DATABASES_NOT_FOUND")
    checks = []
    wave2_connection = None
    try:
        for database in databases:
            uri = f"file:{database.as_posix()}?mode=ro&immutable=1"
            connection = sqlite3.connect(uri, uri=True)
            connection.row_factory = sqlite3.Row
            quick_check = connection.execute("PRAGMA quick_check").fetchone()[0]
            if quick_check != "ok":
                raise RuntimeError(f"M1MA_DATABASE_CHECK_FAILED:{database}:{quick_check}")
            table_count = connection.execute(
                "SELECT count(*) FROM sqlite_master WHERE type='table'"
            ).fetchone()[0]
            checks.append(
                {
                    "path": str(database.relative_to(canonical_root)),
                    "quick_check": quick_check,
                    "tables": table_count,
                }
            )
            if database.name == "M1MA_MEMORY_WAVE2.sqlite3":
                wave2_connection = connection
            else:
                connection.close()
        if wave2_connection is None:
            raise RuntimeError("M1MA_WAVE2_MEMORY_NOT_FOUND")
        retrieval = query_memory.search(
            wave2_connection, "cultura territorio memoria", k=3
        )
        if not retrieval:
            raise RuntimeError("M1MA_MEMORY_RETRIEVAL_FAILED")
    finally:
        if wave2_connection is not None:
            wave2_connection.close()
    return {
        "status": "READY",
        "database_count": len(checks),
        "all_quick_check_ok": True,
        "read_only_retrieval_hits": len(retrieval),
        "databases": checks,
    }


def _check_main_library(canonical_root: Path) -> dict[str, Any]:
    database = canonical_root.parent / MAIN_LIBRARY
    current_sha = _sha256(database)
    if current_sha != EXPECTED_MAIN_LIBRARY_SHA256:
        raise RuntimeError(f"MAIN_LIBRARY_SHA_MISMATCH:{current_sha}")
    uri = f"file:{database.as_posix()}?mode=ro&immutable=1"
    connection = sqlite3.connect(uri, uri=True)
    try:
        quick_check = connection.execute("PRAGMA quick_check").fetchone()[0]
        counts = {
            "chunks": connection.execute("SELECT count(*) FROM chunks").fetchone()[0],
            "fts": connection.execute("SELECT count(*) FROM chunks_fts").fetchone()[0],
            "pending": connection.execute(
                "SELECT count(*) FROM pending_extract"
            ).fetchone()[0],
        }
    finally:
        connection.close()
    expected = {"chunks": 293820, "fts": 293820, "pending": 152}
    if quick_check != "ok" or counts != expected:
        raise RuntimeError(
            f"MAIN_LIBRARY_CHECKPOINT_MISMATCH:{quick_check}:{counts}"
        )
    return {
        "status": "READY",
        "sha256": current_sha,
        "quick_check": quick_check,
        **counts,
        "read_only": True,
    }


def _check_source_tree() -> dict[str, Any]:
    package_root = Path(__file__).resolve().parent
    sources = sorted(package_root.rglob("*.py"))
    parse_failures = []
    classes = 0
    functions = 0
    for source in sources:
        text = source.read_text(encoding="utf-8-sig")
        try:
            tree = ast.parse(text, filename=str(source))
        except SyntaxError as exc:
            parse_failures.append(f"{source.name}:{exc.lineno}:{exc.msg}")
            continue
        classes += sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
        functions += sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            for node in ast.walk(tree)
        )
    required = (
        "engine.py",
        "cognitive_control_plane.py",
        "canoodle_delta.py",
        "episteme_bodger_badger_v1.py",
        "cognitive_ecology_neural_relational_max.py",
        "specialist_neural_council.py",
        "multimodal_event_fusion_max.py",
        "governed_autonomy_controller.py",
        "integrated_runtime.py",
        "m1ma_ductility_runtime.py",
        "seer_humano_runtime.py",
        "seer_coauthorial_fabric.py",
        "seer_humanx_dialogia.py",
        "atlas_knowledge_absorption.py",
        "metacognition_transversal.py",
    )
    missing = [name for name in required if not (package_root / name).is_file()]
    if parse_failures or missing:
        raise RuntimeError(
            f"SOURCE_TREE_FAILED:parse={parse_failures}:missing={missing}"
        )
    return {
        "status": "READY",
        "python_modules": len(sources),
        "classes": classes,
        "named_functions": functions,
        "parse_failures": 0,
        "required_architecture_modules": len(required),
        "local_authorial_filename_denylist": False,
    }


def full_health(canonical_root: Path) -> dict[str, Any]:
    canonical_root = canonical_root.resolve()
    core = canonical_root / CORE_RELATIVE_PATH
    core_sha = _sha256(core)
    if core_sha != EXPECTED_CORE_SHA256:
        raise RuntimeError(f"CORE_SHA_MISMATCH:{core_sha}")

    benchmark = m1ma_ductility_runtime.run_synthetic_retrieval_benchmark()
    metacognitive = metacognition_transversal.evaluate(
        metacognition_transversal.fixture(
            request_id="canonical-health",
            domain="MILK",
            action="reflect",
            human_review=False,
        )
    )
    if metacognitive.get("can_execute") is not False:
        raise RuntimeError("METACOGNITION_AUTHORITY_BOUNDARY_FAILED")

    cdp = build_cdp(
        CDPEnvelope(
            message_type="SELF_STATE_REPORT",
            sender="MILK",
            recipient="CDP",
            payload={"status": "health-check"},
        )
    )
    if not verify_cdp(cdp):
        raise RuntimeError("CDP_INTEGRITY_PROOF_FAILED")
    checks = {
        "source_tree": _check_source_tree(),
        "core": {"status": "READY", "sha256": core_sha},
        "main_library_v4b": _check_main_library(canonical_root),
        "identity": identity_boundary(),
        "m1ma": _check_m1ma_package(),
        "m1ma_memories": _check_m1ma_databases(canonical_root),
        "ductility": {
            "status": "READY" if benchmark.passed else "FAILED",
            "benchmark": benchmark.name,
            "passed": benchmark.passed,
        },
        "seer_humano": {
            "status": "READY",
            "schema": seer_humano_runtime.SCHEMA,
            "controller": seer_humano_runtime.HumanDepthController.__name__,
        },
        "seer_coauthorial": {
            "status": "READY",
            "north": seer_coauthorial_fabric.NORTH,
            "orchestrator": seer_coauthorial_fabric.AnyActionOrchestrator.__name__,
        },
        "seer_humanx_dialogia": {
            "status": "READY",
            "concept": seer_humanx_dialogia.CANONICAL_CONCEPT,
            "orchestrator": seer_humanx_dialogia.SEERHUMANXDialogiaOrchestrator.__name__,
        },
        "atlas_knowledge": {
            "status": "READY",
            "absorber": atlas_knowledge_absorption.ReadOnlyAbsorber.__name__,
            "source_policy": atlas_knowledge_absorption.SourceAuthorityPolicy.__name__,
        },
        "metacognition": {
            "status": "READY",
            "schema": metacognition_transversal.SCHEMA,
            "can_execute": metacognitive["can_execute"],
        },
        "cdp": {
            "status": "READY",
            "protocol": cdp["protocol"],
            "authority": cdp["authority"],
            "integrity_verified": True,
        },
    }
    ready = all(item.get("status") == "READY" for item in checks.values())
    return {
        "status": "MILK_CANONICAL_RUNTIME_READY" if ready else "MILK_RUNTIME_INCOMPLETE",
        "canonical_root": str(canonical_root),
        "checks": checks,
    }
