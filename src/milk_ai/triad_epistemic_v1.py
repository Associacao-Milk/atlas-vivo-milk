
from __future__ import annotations

from dataclasses import dataclass, asdict
from hashlib import sha256
from typing import Any, Dict, List, Mapping, Sequence
import json
import re

import numpy as np
from scipy.optimize import linprog

EPS = 1e-12

def stable_hash_payload(payload: Mapping[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return sha256(raw.encode("utf-8")).hexdigest()

def _safe_prob(x):
    a = np.asarray(x, dtype=float)
    if np.any(a < 0):
        raise ValueError("probabilities must be non-negative")
    s = float(a.sum())
    if not np.isfinite(s) or s <= 0:
        raise ValueError("probabilities must sum to a positive finite value")
    return a / s

def js_divergence(p, q) -> float:
    p = _safe_prob(p)
    q = _safe_prob(q)
    if p.shape != q.shape:
        raise ValueError("p and q must have equal shape")
    m = 0.5 * (p + q)
    def kl(a, b):
        mask = a > 0
        return float(np.sum(a[mask] * np.log((a[mask] + EPS) / (b[mask] + EPS))))
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)

def poincare_distance(u, v) -> float:
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    if u.shape != v.shape:
        raise ValueError("u and v must have equal shape")
    nu = float(np.dot(u, u))
    nv = float(np.dot(v, v))
    if nu >= 1.0 or nv >= 1.0:
        raise ValueError("points must lie strictly inside unit ball")
    diff = float(np.dot(u-v, u-v))
    z = 1.0 + 2.0 * diff / max((1.0 - nu) * (1.0 - nv), EPS)
    return float(np.arccosh(max(z, 1.0)))

def sheaf_obstruction_energy(sections, edges) -> float:
    total = 0.0
    for edge in edges:
        u, v = edge["u"], edge["v"]
        xu = np.asarray(sections[u], dtype=float)
        xv = np.asarray(sections[v], dtype=float)
        ru = np.asarray(edge["Ru"], dtype=float)
        rv = np.asarray(edge["Rv"], dtype=float)
        delta = ru @ xu - rv @ xv
        total += float(np.dot(delta, delta))
    denom = sum(float(np.dot(np.asarray(x, dtype=float), np.asarray(x, dtype=float))) for x in sections.values())
    return total / max(denom, EPS)

def _floyd_warshall(adjacency):
    A = np.asarray(adjacency, dtype=float)
    n = A.shape[0]
    if A.shape != (n, n):
        raise ValueError("adjacency must be square")
    D = np.full((n, n), np.inf, dtype=float)
    np.fill_diagonal(D, 0.0)
    for i in range(n):
        for j in range(n):
            if i != j and A[i, j] > 0:
                D[i, j] = 1.0 / A[i, j]
    for k in range(n):
        D = np.minimum(D, D[:, [k]] + D[[k], :])
    return D

def ollivier_ricci_curvature(adjacency, u: int, v: int, alpha: float = 0.5) -> float:
    A = np.asarray(adjacency, dtype=float)
    n = A.shape[0]
    if not (0 <= u < n and 0 <= v < n):
        raise ValueError("invalid node")
    if A[u, v] <= 0 and A[v, u] <= 0:
        raise ValueError("u-v must be an edge")
    if not (0.0 <= alpha < 1.0):
        raise ValueError("alpha must be in [0,1)")
    D = _floyd_warshall(A)
    d_uv = float(D[u, v])
    if not np.isfinite(d_uv) or d_uv <= 0:
        raise ValueError("edge distance invalid")

    def measure(node):
        w = np.maximum(A[node], 0.0)
        w[node] = 0.0
        s = float(w.sum())
        m = np.zeros(n, dtype=float)
        m[node] = alpha
        if s > 0:
            m += (1.0-alpha) * w / s
        else:
            m[node] = 1.0
        return m

    mu = measure(u)
    nu = measure(v)
    C = D.copy()
    c = C.reshape(-1)
    Aeq = []
    beq = []
    for i in range(n):
        row = np.zeros((n, n), dtype=float); row[i, :] = 1.0
        Aeq.append(row.reshape(-1)); beq.append(mu[i])
    for j in range(n):
        col = np.zeros((n, n), dtype=float); col[:, j] = 1.0
        Aeq.append(col.reshape(-1)); beq.append(nu[j])

    res = linprog(c, A_eq=np.asarray(Aeq), b_eq=np.asarray(beq), bounds=(0, None), method="highs")
    if not res.success:
        raise RuntimeError("optimal transport LP failed: " + res.message)
    return 1.0 - float(res.fun) / d_uv

def airm_distance(P, Q) -> float:
    P = np.asarray(P, dtype=float); Q = np.asarray(Q, dtype=float)
    if P.shape != Q.shape or P.ndim != 2 or P.shape[0] != P.shape[1]:
        raise ValueError("P,Q must be equal square matrices")
    wp, Vp = np.linalg.eigh(0.5*(P+P.T))
    if np.min(wp) <= 0:
        raise ValueError("P must be SPD")
    invsqrt = Vp @ np.diag(1.0/np.sqrt(wp)) @ Vp.T
    M = invsqrt @ Q @ invsqrt
    wm = np.linalg.eigvalsh(0.5*(M+M.T))
    if np.min(wm) <= 0:
        raise ValueError("Q must be SPD")
    return float(np.linalg.norm(np.log(wm)))

def fgw_objective(C1, C2, M, Pi, alpha: float = 0.5) -> float:
    C1 = np.asarray(C1, dtype=float); C2 = np.asarray(C2, dtype=float)
    M = np.asarray(M, dtype=float); Pi = np.asarray(Pi, dtype=float)
    if Pi.shape != M.shape:
        raise ValueError("Pi and M must match")
    if C1.shape != (Pi.shape[0], Pi.shape[0]) or C2.shape != (Pi.shape[1], Pi.shape[1]):
        raise ValueError("distance matrices incompatible with coupling")
    if not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha must be in [0,1]")
    feature = float(np.sum(M * Pi))
    struct = 0.0
    for i in range(Pi.shape[0]):
        for j in range(Pi.shape[1]):
            if Pi[i,j] == 0: continue
            for k in range(Pi.shape[0]):
                for l in range(Pi.shape[1]):
                    if Pi[k,l] == 0: continue
                    struct += (C1[i,k]-C2[j,l])**2 * Pi[i,j]*Pi[k,l]
    return (1.0-alpha)*feature + alpha*struct

def kuramoto_order_parameter(theta) -> float:
    theta = np.asarray(theta, dtype=float)
    if theta.size == 0:
        raise ValueError("theta cannot be empty")
    return float(abs(np.mean(np.exp(1j*theta))))

def hodge_decompose_edge_flow(B1, B2, flow):
    B1 = np.asarray(B1, dtype=float); B2 = np.asarray(B2, dtype=float); f = np.asarray(flow, dtype=float)
    if B1.shape[1] != f.shape[0] or B2.shape[0] != f.shape[0]:
        raise ValueError("boundary dimensions mismatch")
    phi, *_ = np.linalg.lstsq(B1.T, f, rcond=None)
    grad = B1.T @ phi
    residual = f - grad
    psi, *_ = np.linalg.lstsq(B2, residual, rcond=None)
    curl = B2 @ psi
    harmonic = f - grad - curl
    return {
        "gradient": grad, "curl": curl, "harmonic": harmonic,
        "reconstruction_error": float(np.linalg.norm(f - grad - curl - harmonic)),
    }

def expected_calibration_error(confidence, correct, n_bins: int = 10) -> float:
    conf = np.asarray(confidence, dtype=float); corr = np.asarray(correct, dtype=float)
    if conf.shape != corr.shape:
        raise ValueError("confidence and correct must match")
    if np.any((conf < 0)|(conf > 1)):
        raise ValueError("confidence must be in [0,1]")
    edges = np.linspace(0.0, 1.0, n_bins+1)
    ece = 0.0; n = max(len(conf),1)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i+1]
        mask = (conf >= lo) & ((conf < hi) if i < n_bins-1 else (conf <= hi))
        if np.any(mask):
            ece += float(np.sum(mask))/n * abs(float(conf[mask].mean()) - float(corr[mask].mean()))
    return float(ece)

@dataclass(frozen=True)
class EpistemicProposal:
    motor_origem: str
    observation: Dict[str, Any]
    hypothesis: Dict[str, Any]
    evidence: List[Dict[str, Any]]
    counterevidence: List[Dict[str, Any]]
    uncertainty: float
    provenance_hash: str
    territorial_context: Any
    minority_signal_preserved: bool = True
    original_input_preserved: bool = True
    human_authority_required: bool = True
    runtime_authority: bool = False
    advisory_only: bool = True
    def to_dict(self): return asdict(self)

def _tokens(text: str):
    return re.findall(r"[\wÀ-ÖØ-öø-ÿ'-]+", text.lower(), flags=re.UNICODE)

class LexicoSoberano:
    name = "LEXICO_SOBERANO"
    def analyze(self, payload, provenance_hash):
        text = str(payload.get("text","")); toks = _tokens(text); counts = {}
        for t in toks: counts[t] = counts.get(t,0)+1
        rare = sorted([t for t,c in counts.items() if c == 1])[:50]
        ref = payload.get("reference_distribution"); js = None
        if isinstance(ref, dict) and counts:
            vocab = sorted(set(ref)|set(counts)); p = [counts.get(v,0) for v in vocab]; q = [ref.get(v,0) for v in vocab]
            if sum(q) > 0: js = js_divergence(p,q)
        sheaf = None
        if payload.get("sheaf_sections") is not None and payload.get("sheaf_edges") is not None:
            sheaf = sheaf_obstruction_energy(payload["sheaf_sections"], payload["sheaf_edges"])
        return EpistemicProposal(
            self.name,
            {"token_count":len(toks),"unique_tokens":len(counts),"singleton_terms":rare,"js_divergence":js,"sheaf_obstruction":sheaf},
            {"type":"semantic_accessibility_candidate","claim":"preserve local lexical distinctions before normalization"},
            [{"type":"observable","value":"lexical statistics computed without semantic rewriting"}],
            [] if toks else [{"type":"missing_signal","value":"no lexical content"}],
            0.15 if toks else 0.85,
            provenance_hash, payload.get("territorial_context")
        )

class AbissalDivergente:
    name = "ABISSAL_DIVERGENTE"
    def analyze(self, payload, provenance_hash):
        obs = {}; evidence = []; counter = []
        if payload.get("poincare_points"):
            pts = [np.asarray(x,dtype=float) for x in payload["poincare_points"]]
            dists = [poincare_distance(pts[i],pts[j]) for i in range(len(pts)) for j in range(i+1,len(pts))]
            obs["poincare_mean_pair_distance"] = float(np.mean(dists)) if dists else 0.0
            evidence.append({"type":"hyperbolic_geometry","value":"pairwise Poincare distances"})
        if payload.get("graph_adjacency") is not None and payload.get("graph_edge") is not None:
            u,v = payload["graph_edge"]
            obs["ollivier_ricci_curvature"] = float(ollivier_ricci_curvature(payload["graph_adjacency"], int(u), int(v)))
            evidence.append({"type":"graph_geometry","value":"OR curvature on declared edge"})
            counter.append({"type":"interpretation_limit","value":"curvature is structural, not a direct social-power label"})
        return EpistemicProposal(
            self.name, obs,
            {"type":"divergent_route_candidate","claim":"surface structurally non-redundant alternatives without treating novelty as truth"},
            evidence, counter, 0.25 if obs else 0.8, provenance_hash, payload.get("territorial_context")
        )

class CarneCommunitas:
    name = "CARNE_COMMUNITAS"
    def analyze(self, payload, provenance_hash):
        obs = {}; evidence = []; counter = []
        if payload.get("spd_pair"):
            P,Q = payload["spd_pair"]; obs["airm_distance"] = airm_distance(P,Q)
            evidence.append({"type":"spd_geometry","value":"affine-invariant covariance distance"})
        if payload.get("phases") is not None:
            r = kuramoto_order_parameter(payload["phases"]); obs["kuramoto_order_parameter"] = r
            evidence.append({"type":"phase_synchrony","value":r})
            counter.append({"type":"interpretation_limit","value":"synchrony is not equivalent to emotion, identity, or communitas"})
        if payload.get("fgw") is not None:
            f = payload["fgw"]
            obs["fgw_objective"] = fgw_objective(f["C1"],f["C2"],f["M"],f["Pi"],float(f.get("alpha",0.5)))
            evidence.append({"type":"multimodal_structure","value":"FGW objective for supplied coupling"})
        return EpistemicProposal(
            self.name, obs,
            {"type":"multimodal_relation_candidate","claim":"relate modalities while preserving observational/interpretive boundary"},
            evidence, counter, 0.25 if obs else 0.8, provenance_hash, payload.get("territorial_context")
        )

class TriadeCognitivaShadow:
    def __init__(self): self.engines = [LexicoSoberano(), AbissalDivergente(), CarneCommunitas()]
    def analyze(self, payload):
        canonical_payload = dict(payload)
        provenance_hash = stable_hash_payload(canonical_payload)
        proposals = [e.analyze(canonical_payload, provenance_hash).to_dict() for e in self.engines]
        return {
            "schema":"MILK_EPISTEMIC_PROPOSAL_SET_V21",
            "provenance_hash":provenance_hash,
            "original_input_preserved":True,
            "advisory_only":True,
            "runtime_authority":False,
            "human_authority_required":True,
            "proposals":proposals,
            "capabilities":{
                "cellular_sheaf_obstruction":"EXECUTABLE",
                "poincare_distance":"EXECUTABLE",
                "ollivier_ricci":"EXECUTABLE_SMALL_GRAPH_LP",
                "fgw":"EXECUTABLE_OBJECTIVE_ONLY_NO_SOLVER",
                "spd_airm":"EXECUTABLE",
                "hodge_decomposition":"EXECUTABLE",
                "kuramoto_order_parameter":"EXECUTABLE_OBSERVABLE_ONLY",
                "uncertainty_calibration_ece":"EXECUTABLE_VALIDATION_METRIC",
            }
        }

def install_shadow_bridge(RuntimeResearchBridge):
    marker = "_milk_triad_shadow_v21"; method_name = "triad_epistemic_shadow"
    if getattr(RuntimeResearchBridge, marker, False):
        return {"installed":False,"already_installed":True,"marker":marker,"method":method_name}
    triad = TriadeCognitivaShadow()
    def triad_epistemic_shadow(self, payload):
        return triad.analyze(payload)
    triad_epistemic_shadow.__name__ = method_name
    setattr(RuntimeResearchBridge, method_name, triad_epistemic_shadow)
    setattr(RuntimeResearchBridge, marker, True)
    return {"installed":True,"already_installed":False,"marker":marker,"method":method_name}
