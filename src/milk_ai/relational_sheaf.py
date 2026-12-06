"""Additive graph cohomology and event preservation, not human interpretation.

Graph-only real cellular sheaves: H0 = ker(delta), H1 = C1 / im(delta).
No faces, no diagnosis, no hidden-state extraction, no automatic consensus.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import numpy as np


def _finite_matrix(value):
    a = np.asarray(value, dtype=np.float64)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError('FINITE_TWO_DIMENSIONAL_RESTRICTION_REQUIRED')
    return a


def graph_sheaf_analysis(sections, edges, *, relative_tolerance=1e-10):
    """Actual finite-dimensional graph cohomology, preserving all input values.

    Numeric rank is reported with its tolerance and singular values. Residual
    energy is separate from H1. Neither is an ethical or cultural judgement.
    """
    if not isinstance(sections, dict) or not sections or not isinstance(edges, list):
        raise ValueError('EXPLICIT_NONEMPTY_SECTION_MAP_AND_EDGE_LIST_REQUIRED')
    if type(relative_tolerance) not in (int, float) or not math.isfinite(relative_tolerance) or not 0 < relative_tolerance < 1:
        raise ValueError('FINITE_RELATIVE_RANK_TOLERANCE_REQUIRED')
    vectors = {}
    for key, value in sections.items():
        if not isinstance(key, str) or not key:
            raise ValueError('EXPLICIT_NODE_IDENTIFIER_REQUIRED')
        a = np.asarray(value, dtype=np.float64)
        if a.ndim != 1 or not a.size or not np.isfinite(a).all():
            raise ValueError('FINITE_NONEMPTY_SECTION_VECTOR_REQUIRED')
        vectors[key] = a
    offsets = {}; columns = 0
    for key, a in vectors.items():
        offsets[key] = columns; columns += a.size
    if columns > 2048 or len(edges) > 2048:
        raise ValueError('LARGE_SHEAF_REQUIRES_SEPARATE_SPARSE_BUDGET_REVIEW')
    blocks = []; identities = set(); rows = 0
    for edge in edges:
        if not isinstance(edge, dict) or not isinstance(edge.get('id'), str) or not edge['id'] or edge['id'] in identities:
            raise ValueError('UNIQUE_EXPLICIT_EDGE_IDENTIFIER_REQUIRED')
        identities.add(edge['id']); u = edge['u']; v = edge['v']
        if u not in vectors or v not in vectors:
            raise ValueError('UNKNOWN_ENDPOINT_RETAINED_FOR_REVIEW')
        ru = _finite_matrix(edge['Ru']); rv = _finite_matrix(edge['Rv'])
        if ru.shape[0] != rv.shape[0] or ru.shape[0] == 0 or ru.shape[1] != vectors[u].size or rv.shape[1] != vectors[v].size:
            raise ValueError('RESTRICTION_AND_STALK_DIMENSIONS_MUST_MATCH')
        rows += ru.shape[0]
        if rows > 2048:
            raise ValueError('LARGE_SHEAF_REQUIRES_SEPARATE_SPARSE_BUDGET_REVIEW')
        block = np.zeros((ru.shape[0], columns))
        block[:, offsets[u]:offsets[u] + vectors[u].size] += ru
        block[:, offsets[v]:offsets[v] + vectors[v].size] -= rv
        blocks.append(block)
    delta = np.concatenate(blocks) if blocks else np.zeros((0, columns))
    x = np.concatenate(list(vectors.values())); residual = delta @ x
    # Full bases permit checking H0 and the orthogonal H1 representative.
    U, singular, Vh = np.linalg.svd(delta, full_matrices=True)
    tolerance = relative_tolerance * (float(singular[0]) if singular.size else 0.0)
    rank = int(np.sum(singular > tolerance))
    h0 = Vh[rank:].T; h1 = U[:, rank:]
    return {'sections_original': deepcopy(sections), 'edges_original': deepcopy(edges),
            'coboundary_matrix': delta.tolist(), 'residual': residual.tolist(),
            'residual_energy': float(residual @ residual), 'rank': rank,
            'H0_dimension': columns - rank, 'H1_dimension': rows - rank,
            'H0_basis': h0.tolist(), 'H1_orthogonal_representatives': h1.tolist(),
            'singular_values': singular.tolist(), 'absolute_rank_tolerance': tolerance,
            'relative_rank_tolerance': relative_tolerance,
            'scope': 'REAL_GRAPH_COCHAIN_COMPLEX_NO_TWO_DIMENSIONAL_FACES',
            'identity_or_sacredness_inferred': False, 'consensus_forced': False}


def preserve_event_state(state, event):
    """Silence is a legitimate expression; time alone never expires memory."""
    if not isinstance(state, dict) or not isinstance(event, dict):
        raise ValueError('EXPLICIT_STATE_AND_EVENT_REQUIRED')
    kind = event.get('kind')
    if kind not in {'SILENCE_EXPRESSION', 'OBSERVATION', 'UNKNOWN', 'WITHHELD'}:
        raise ValueError('UNRECOGNIZED_EVENT_REQUIRES_REVIEW_WITH_ORIGINAL_PRESERVED')
    dt = event.get('elapsed_seconds')
    if type(dt) not in (int, float) or not math.isfinite(dt) or dt < 0:
        raise ValueError('FINITE_NONNEGATIVE_ELAPSED_SECONDS_REQUIRED')
    return {'state_original': deepcopy(state), 'state_preserved': deepcopy(state),
            'event_original': deepcopy(event), 'expression_state': kind,
            'silence_meaning_inferred': False, 'publication_authorized': False,
            'memory_expired': False, 'implicit_weight_update': False}


def resource_work_decision(state, telemetry, *, max_temperature_c, min_battery_fraction):
    """Defer work instead of destroying memory; telemetry is caller-provided."""
    limits = [max_temperature_c, min_battery_fraction]
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in limits) or not 0 <= min_battery_fraction <= 1:
        raise ValueError('EXPLICIT_FINITE_HARDWARE_LIMITS_REQUIRED')
    if not isinstance(telemetry, dict):
        raise ValueError('EXPLICIT_TELEMETRY_REQUIRED')
    temp = telemetry.get('temperature_c'); battery = telemetry.get('battery_fraction')
    valid = all(type(x) in (int, float) and math.isfinite(x) for x in (temp, battery)) and 0 <= battery <= 1
    decision = 'REVIEW_TELEMETRY' if not valid else ('DEFER_NEW_COMPUTE' if temp > max_temperature_c or battery < min_battery_fraction else 'WITHIN_DECLARED_BUDGET')
    return {'decision': decision, 'state_preserved': deepcopy(state),
            'telemetry_original': deepcopy(telemetry), 'physical_sensor_verified': False,
            'energy_saving_measured': False, 'weights_or_sources_destroyed': False}


def register_sheaf_executor(creative_session):
    """Register on the existing native engine; retain its authorization/evaluation."""
    from .creative_engineering import RegisteredExecutor
    definitions = {'DocumentedGraphSheaf': {'input': {'required': {
        'sections_json': ('STRING',), 'edges_json': ('STRING',)}},
        'output': ['DOCUMENTED_GRAPH_SHEAF_ANALYSIS']}}
    def execute(workflow, request):
        if len(workflow) != 1:
            raise ValueError('ONE_EXPLICIT_SHEAF_NODE_REQUIRED')
        node = next(iter(workflow.values()))
        if node.get('class_type') != 'DocumentedGraphSheaf':
            raise ValueError('REGISTERED_SHEAF_NODE_REQUIRED')
        cfg = node['inputs']
        if len(cfg['sections_json']) + len(cfg['edges_json']) > 1_000_000:
            raise ValueError('LARGE_DOCUMENTED_GRAPH_REQUIRES_BUDGET_REVIEW')
        result = graph_sheaf_analysis(json.loads(cfg['sections_json']), json.loads(cfg['edges_json']))
        return {'request_original': deepcopy(request), 'analysis': result,
                'external_service_called': False, 'model_weights_changed': False}
    sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    entry = RegisteredExecutor('milk.documented_graph_sheaf.v1', sha, execute, definitions,
                               'PT_DECLARED_LOCAL_PROCESSING', False, 'graph-sheaf.v1')
    creative_session.register_executor(entry)
    return {'registered_executor': entry.name, 'implementation_sha256': sha,
            'previous_executors_replaced': False, 'definitions': definitions}
