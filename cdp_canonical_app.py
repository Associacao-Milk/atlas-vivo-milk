from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from milk_cdp_protocol import ALLOWED_TYPES, CDPEnvelope, build, verify


app = FastAPI(
    title="CDP — Protocolo Soberano Separado",
    version="2026.10.17-v6",
    description="Fronteira separada para envelopes consultivos MILK/MAIS.",
)


class BuildRequest(BaseModel):
    message_type: str
    sender: str = Field(..., min_length=1)
    recipient: str = Field(..., min_length=1)
    payload: dict[str, Any] = Field(default_factory=dict)
    authority: Literal["NONE", "ADVISORY", "SHADOW_REQUEST"] = "ADVISORY"


class VerifyRequest(BaseModel):
    envelope: dict[str, Any]


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "status": "CDP ativo",
        "runtime": "CDP_CANONICAL_V6",
        "separate_from_milk": True,
        "separate_from_mais": True,
        "allowed_authority": ["NONE", "ADVISORY", "SHADOW_REQUEST"],
        "execution_authority": False,
        "timestamp": _utc_now(),
    }


@app.get("/api/v1/cdp/health")
def health() -> dict[str, Any]:
    probe = build(CDPEnvelope(
        message_type="SELF_STATE_REPORT",
        sender="CDP",
        recipient="AUDIT",
        payload={"probe": True},
        authority="NONE",
    ))
    return {
        "status": "READY" if verify(probe) else "FAIL",
        "protocol": "CDP/1.0",
        "allowed_types": sorted(ALLOWED_TYPES),
        "tamper_evident": verify(probe),
        "production_authority": False,
        "training_authority": False,
        "publication_authority": False,
    }


@app.post("/api/v1/cdp/build")
def build_envelope(request: BuildRequest) -> dict[str, Any]:
    return build(CDPEnvelope(**request.model_dump()))


@app.post("/api/v1/cdp/verify")
def verify_envelope(request: VerifyRequest) -> dict[str, Any]:
    return {"valid": verify(request.envelope), "execution_authority": False}
