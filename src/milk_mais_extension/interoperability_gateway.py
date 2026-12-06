"""Authorial API refined as an explicit boundary; no automatic network or execution.

Providers must be attached by deployment host. No mock fallback in production routes.
Original authorial routes preserved. This module does not certify legal compliance.
"""
import math
import json
import copy
import inspect
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Literal
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


class TerritoryQueryRequest(BaseModel):
    model_config = {'extra':'forbid', 'strict':True}
    bounding_box: List[float]
    layers: List[str]
    semantic_filter: Optional[str] = None
    crs: Literal['EPSG:4326'] = 'EPSG:4326'


class InferenceRequest(BaseModel):
    model_config = {'extra':'forbid', 'strict':True}
    prompt_corpus: str = Field(..., min_length=1)
    context_domain: str = Field(..., min_length=1)
    iso_risk_level: str = 'minimal'


def validate_geojson_collection(collection):
    """Validate RFC 7946 structural requirements without rewriting any field.

    Foreign members, cultural properties, extra position dimensions and null
    geometry remain intact. This does not verify factual coordinates or rights.
    """
    def number(value):
        return type(value) in (int, float) and math.isfinite(value)

    def position(value):
        if not isinstance(value, list) or len(value) < 2 or not all(number(v) for v in value):
            raise ValueError('Numeric position with at least two dimensions required')

    def line(value, ring=False):
        if not isinstance(value, list) or len(value) < (4 if ring else 2):
            raise ValueError('Insufficient line/ring positions')
        for item in value:
            position(item)
        if ring and value[0] != value[-1]:
            raise ValueError('Linear ring must be closed')

    def polygon(value):
        if not isinstance(value, list):
            raise ValueError('Polygon coordinate array required')
        for item in value:
            line(item, ring=True)

    def geometry(value):
        if value is None:
            return
        if not isinstance(value, dict):
            raise ValueError('Geometry object required')
        kind = value.get('type')
        if kind == 'GeometryCollection':
            values = value.get('geometries')
            if not isinstance(values, list) or any(item is None for item in values):
                raise ValueError('GeometryCollection object members required')
            for item in values:
                geometry(item)
            return
        if kind not in {'Point','MultiPoint','LineString','MultiLineString','Polygon','MultiPolygon'}:
            raise ValueError('Unsupported GeoJSON geometry type')
        values = value.get('coordinates')
        if not isinstance(values, list):
            raise ValueError('Coordinate array required')
        if not values:
            return  # RFC 7946 permits processors to interpret these as null.
        if kind == 'Point':
            position(values)
        elif kind == 'MultiPoint':
            for item in values:
                position(item)
        elif kind == 'LineString':
            line(values)
        elif kind == 'MultiLineString':
            for item in values:
                line(item)
        elif kind == 'Polygon':
            polygon(values)
        else:
            for item in values:
                polygon(item)

    if not isinstance(collection, dict) or collection.get('type') != 'FeatureCollection' or not isinstance(collection.get('features'), list):
        raise ValueError('FeatureCollection required')
    for feature in collection['features']:
        if not isinstance(feature, dict) or feature.get('type') != 'Feature' or 'geometry' not in feature or 'properties' not in feature:
            raise ValueError('Feature type, geometry and properties required')
        if feature['properties'] is not None and not isinstance(feature['properties'], dict):
            raise ValueError('Properties object or null required')
        geometry(feature['geometry'])
    json.dumps(collection, allow_nan=False)


def create_app(*, authenticate=None, authorize=None, territory_provider=None,
               inference_provider=None, cdp_receive=None, cdp_allowed_types=None,
               cdp_replay_guard=None):
    """Host callbacks are trusted code, never credentials or flags from payload.

    authenticate(request) returns an authenticated system identity or raises.
    authorize(identity, operation, payload) checks current purpose/rights and returns True.
    Providers are async; territory provider receives the entire validated query.
    Risk supplied by caller is descriptive and grants no permission.
    """
    app = FastAPI(title='MILK Ecosystem - Sovereign Interoperability Gateway', version='1.2.0')

    async def permit(request, operation, payload):
        if authenticate is None:
            raise HTTPException(503, 'Authentication provider not configured')
        try:
            identity = await authenticate(request)
        except Exception:
            raise HTTPException(401, 'Authentication failed')
        if not isinstance(identity, str) or not identity.strip():
            raise HTTPException(401, 'Authenticated identity required')
        await permission_for_identity(identity, operation, payload)
        return identity

    async def permission_for_identity(identity, operation, payload):
        # Recheck current permission without re-authenticating as another subject.
        if authorize is None:
            raise HTTPException(503, 'Authorization provider not configured')
        try:
            decision = await authorize(identity, operation, copy.deepcopy(payload))
        except Exception:
            raise HTTPException(403, 'Authorization failed')
        if decision is not True:
            raise HTTPException(403, 'Current permission denied')

    @app.post('/v1/territory/context')
    async def territory_context(payload: TerritoryQueryRequest, request: Request):
        bbox = payload.bounding_box
        # Explicit latitude/longitude convention retained from authorial payload.
        if len(bbox) != 4 or not all(math.isfinite(v) for v in bbox):
            raise HTTPException(422, 'Four finite coordinates required')
        south, west, north, east = bbox
        if not (-90 <= south <= north <= 90 and -180 <= west <= east <= 180):
            raise HTTPException(422, 'Expected [lat_min, lon_min, lat_max, lon_max] in EPSG:4326')
        if not payload.layers or any(not value.strip() for value in payload.layers):
            raise HTTPException(422, 'Explicit nonempty layers required')
        data = payload.model_dump() if hasattr(payload, 'model_dump') else payload.dict()
        await permit(request, 'territory.context', data)
        if territory_provider is None:
            raise HTTPException(503, 'Territorial connectors not attached; no fabricated fallback')
        try:
            result = await territory_provider(data)
            if not isinstance(result, dict) or result.get('type') != 'FeatureCollection' or not isinstance(result.get('features'), list) or not result.get('provenance'):
                raise ValueError('Attributed feature collection required')
            validate_geojson_collection(result)
        except Exception:
            raise HTTPException(502, 'Territorial provider failed or returned invalid evidence')
        return {'status':'provider_result', 'compliance_state':'NOT_CERTIFIED', 'data':result}

    @app.post('/v1/milk-ia/inference-audit')
    async def milk_ia_inference(payload: InferenceRequest, request: Request):
        if not payload.prompt_corpus.strip() or not payload.context_domain.strip():
            raise HTTPException(422, 'Nonblank prompt and domain required')
        data = payload.model_dump() if hasattr(payload, 'model_dump') else payload.dict()
        await permit(request, 'milk.inference', data)
        if inference_provider is None:
            raise HTTPException(503, 'MILK inference provider not attached')
        try:
            result = await inference_provider(data)
            if not isinstance(result, dict) or not isinstance(result.get('response_text'), str) or not result.get('model_reference'):
                raise ValueError('Attributed model response required')
            json.dumps(result, allow_nan=False)
        except Exception:
            raise HTTPException(502, 'MILK provider failed or returned invalid attribution')
        return {'response_text':result['response_text'], 'model_reference':result['model_reference'],
                'semantic_smoke_score':None,
                'audit_trail':{'timestamp':datetime.now(timezone.utc).isoformat(),
                               'compliance_state':'NOT_CERTIFIED', 'operation':'milk.inference'},
                'experience_execution':False}

    @app.post('/v1/cdp/messages')
    async def cdp_messages(request: Request):
        # Bound stream prevents unrestricted body allocation.
        raw = bytearray()
        async for chunk in request.stream():
            raw.extend(chunk)
            if len(raw) > 1048576:
                raise HTTPException(413, 'CDP message too large')
        identity = await permit(request, 'cdp.receive', {'body_bytes':len(raw)})
        if cdp_receive is None or cdp_allowed_types is None or cdp_replay_guard is None:
            raise HTTPException(503, 'Native CDP ingress or durable replay guard not attached')
        try:
            # Route permission already checked. Per-message permission checked below.
            message = cdp_receive(bytes(raw), authenticated_sender=identity,
                                  local_recipient='MAIS', authorize=lambda *args:True,
                                  allowed_types=cdp_allowed_types)
        except ValueError:
            raise HTTPException(422, 'CDP envelope rejected')
        await permission_for_identity(identity, 'cdp.' + message['message_type'], message)
        try:
            accepted = cdp_replay_guard(identity, copy.deepcopy(message))
            if inspect.isawaitable(accepted):
                accepted = await accepted
        except Exception:
            raise HTTPException(503, 'CDP replay guard unavailable')
        if accepted is not True:
            raise HTTPException(409, 'CDP message expired or already received')
        return {'status':'VALIDATED_ADVISORY_ONLY', 'message':message, 'execution':False}

    @app.get('/health')
    async def health_check():
        return {'status':'boundary_process_available', 'authentication_configured':authenticate is not None,
                'authorization_configured':authorize is not None,
                'territory_provider_configured':territory_provider is not None,
                'inference_provider_configured':inference_provider is not None,
                'cdp_replay_guard_configured':cdp_replay_guard is not None,
                'production_ready':False, 'timestamp':datetime.now(timezone.utc).isoformat()}
    return app


# Safe unconfigured default: never simulates successful inference or broker data.
app = create_app()


def create_native_app(*, cdp_replay_db=None, **providers):
    """Explicit composition for installed MAIS package; host owns authentication.

    Does not start a server. Never treats CDP advisory messages as executable actions.
    """
    from .cdp_ingress import receive
    from .cdp_replay_ledger import ReplayLedger
    from milk_ai.mais_cdp_envelope_v7 import ALLOWED_TYPES
    if 'cdp_receive' in providers or 'cdp_allowed_types' in providers or 'cdp_replay_guard' in providers:
        raise ValueError('Native CDP bindings cannot be replaced via providers')
    ledger = ReplayLedger(cdp_replay_db) if cdp_replay_db is not None else None
    guard = (lambda identity, message: ledger.claim(identity, message)) if ledger is not None else None
    return create_app(cdp_receive=receive, cdp_allowed_types=ALLOWED_TYPES,
                      cdp_replay_guard=guard, **providers)
