from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from milk_ai.integrated_runtime import identity_boundary
from milk_ai.retrieval import CanonicalLibraryRetriever
from milk_ai.m1ma_internal.creative_kernel.contracts import CreativeInput
from milk_ai.m1ma_internal.creative_kernel.creative_act import M1MACreativeKernel
from milk_cdp_protocol import CDPEnvelope, build, verify


def test_milk_mais_boundary_is_computed_from_runtime_imports():
    identity = identity_boundary()
    assert identity["milk_is_not_mais"] is True
    assert identity["m1ma_module"].startswith("milk_ai.m1ma_internal.")


def test_m1ma_is_physically_internal_to_milk_package():
    identity = identity_boundary()
    assert identity["m1ma_internal"] is True
    module_path = Path(inspect.getfile(M1MACreativeKernel)).as_posix()
    assert "/milk_ai/m1ma_internal/" in module_path


def test_cdp_is_physically_separate_from_milk_package():
    identity = identity_boundary()
    assert identity["cdp_separate"] is True
    assert identity["cdp_module"] == "milk_cdp_protocol.envelope"


def test_cdp_blocks_execution_authority():
    with pytest.raises(ValueError, match="cannot grant production authority"):
        build(
            CDPEnvelope(
                message_type="SELF_STATE_REPORT",
                sender="MILK",
                recipient="MAIS",
                payload={},
                authority="EXECUTE",
            )
        )


def test_cdp_detects_payload_tampering():
    body = build(
        CDPEnvelope(
            message_type="SELF_STATE_REPORT",
            sender="MILK",
            recipient="MAIS",
            payload={"status": "ok"},
        )
    )
    assert verify(body) is True
    body["payload"] = {"status": "altered"}
    assert verify(body) is False


def test_m1ma_creative_cycle_keeps_full_trace():
    result = M1MACreativeKernel().creative_act(
        CreativeInput(content="escuta plural do território e da memória")
    )
    assert len(result.trace) == 17
    assert result.input_fingerprint


def test_runtime_does_not_execute_external_builders():
    runtime = Path(inspect.getfile(identity_boundary)).read_text(encoding="utf-8-sig")
    assert "subprocess" not in runtime
    assert "exec(" not in runtime


def test_complete_v4b_library_is_queryable_without_reindexing():
    root = Path(
        __import__("os").environ.get(
            "MILK_CANONICAL_ROOT", r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO"
        )
    )
    database = (
        root.parent
        / "AppData/Local/MILK_BIBLIOTECA_COGNITIVA_SOBERANA_PERMANENTE"
        / "MILK_BIBLIOTECA_PERMANENTE.sqlite"
    )
    retriever = CanonicalLibraryRetriever(database)
    assert retriever.chunk_count == 293820
    hits = retriever.search("cultura território memória", limit=3)
    assert len(hits) == 3
    assert all(hit.metadata["read_only"] is True for hit in hits)
