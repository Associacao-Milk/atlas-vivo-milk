from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import threading
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")
POLICY_PATH = ROOT / "data" / "cognitive_context_distillation_v1" / "POLICY.json"

_LOCK = threading.RLock()
_STATE: dict[int, dict] = {}

STOP = {
    "a","o","as","os","de","da","do","das","dos","e","em","no","na","nos","nas",
    "um","uma","uns","umas","para","por","com","sem","que","se","ao","aos","à","às",
    "the","a","an","of","to","and","in","on","for","with","without","is","are","be"
}
TOKEN = re.compile(r"[\wÀ-ÿ'-]{3,}", re.UNICODE)
SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n+")
DIVERGENCE = re.compile(
    r"\b(?:mas|porém|porem|contudo|todavia|diverge|divergente|discorda|contradiz|"
    r"controvers[oa]|disputa|alternativ[oa]|however|but|diverg|contradict|disput)\w*",
    re.I,
)
STRUCTURAL = re.compile(
    r"\b(?:fonte|source|proveni[eê]ncia|provenance|territ[oó]rio|territory|"
    r"comunidade|community|l[ií]ngua|language|perspectiva|perspective|"
    r"evid[eê]ncia|evidence|arquivo|archive|risco|risk)\b",
    re.I,
)

TEXT_KEYS = ("text","content","body","passage","snippet","summary","excerpt")
ID_KEYS = ("source_id","source","document_id","doc_id","id")
VIEW_KEYS = ("community","language","lang","territory","region","locale","epistemic_position","perspective","viewpoint")

DEFAULT_POLICY = {
    "schema": "milk.cognitive_context_distillation.policy.v1",
    "mode": "SHADOW",
    "question_budget_chars": 5000,
    "evidence_budget_chars": 7000,
    "min_chars_per_source": 550,
    "max_chars_per_source": 2200,
    "min_total_reduction_ratio_for_candidate": 0.35,
    "require_all_sources": True,
    "require_all_explicit_views": True,
    "no_sensitive_attribute_inference": True,
}

def _load_policy() -> dict:
    p = dict(DEFAULT_POLICY)
    try:
        if POLICY_PATH.exists():
            d = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                p.update(d)
    except Exception:
        pass
    return p

def _words(text: str) -> list[str]:
    return [w.casefold() for w in TOKEN.findall(str(text or "")) if w.casefold() not in STOP]

def _jaccard(a: str, b: str) -> float:
    A, B = set(_words(a)), set(_words(b))
    if not A or not B:
        return 0.0
    return len(A & B) / max(1, len(A | B))

def _as_dict(x: Any) -> dict:
    if isinstance(x, dict):
        return x
    if hasattr(x, "to_dict"):
        try:
            d = x.to_dict()
            return d if isinstance(d, dict) else {}
        except Exception:
            return {}
    if hasattr(x, "__dict__"):
        try:
            return dict(x.__dict__)
        except Exception:
            return {}
    return {}

def _first(d: dict, keys) -> Any:
    for k in keys:
        v = d.get(k)
        if v not in (None, "", [], {}):
            return v
    md = d.get("metadata")
    if isinstance(md, dict):
        for k in keys:
            v = md.get(k)
            if v not in (None, "", [], {}):
                return v
    return None

def _source_id(d: dict, idx: int) -> str:
    v = _first(d, ID_KEYS)
    if v is not None:
        return str(v)
    basis = repr(sorted((str(k), str(v)) for k,v in d.items() if k not in TEXT_KEYS))
    return "anonymous_" + hashlib.sha256(f"{idx}:{basis}".encode("utf-8")).hexdigest()[:12]

def _explicit_views(d: dict) -> set[tuple[str,str]]:
    out = set()
    md = d.get("metadata") if isinstance(d.get("metadata"), dict) else {}
    for k in VIEW_KEYS:
        v = d.get(k, md.get(k))
        if v not in (None, "", [], {}):
            if isinstance(v, (list,tuple,set)):
                for item in v:
                    out.add((k, str(item)))
            else:
                out.add((k, str(v)))
    return out

def _text_from_hit(d: dict) -> tuple[str,str]:
    for k in TEXT_KEYS:
        v = d.get(k)
        if isinstance(v, str) and v.strip():
            return k, v
    md = d.get("metadata")
    if isinstance(md, dict):
        for k in TEXT_KEYS:
            v = md.get(k)
            if isinstance(v, str) and v.strip():
                return f"metadata.{k}", v
    # conservative fallback: only long scalar string
    candidates = [(k,v) for k,v in d.items() if isinstance(v,str) and len(v) > 256]
    if candidates:
        k,v = max(candidates, key=lambda kv: len(kv[1]))
        return k,v
    return "text",""

def _anchor_terms(question: str) -> set[str]:
    # first portion is preserved as the likely user intent; no semantic rewriting
    head = str(question or "")[:2200]
    return set(_words(head))

def _unit_score(unit: str, anchor: set[str], source_bonus: float = 0.0, view_bonus: float = 0.0) -> float:
    uw = set(_words(unit))
    if anchor and uw:
        rel = len(anchor & uw) / math.sqrt(max(1, len(anchor)) * max(1, len(uw)))
    else:
        rel = 0.0
    structural = 1.0 if STRUCTURAL.search(unit or "") else 0.0
    divergent = 1.0 if DIVERGENCE.search(unit or "") else 0.0
    # Operational objective:
    # relevance + provenance/source coverage + explicit-view coverage + divergence cue - redundancy (applied greedily)
    return 4.0*rel + 0.8*structural + 1.0*divergent + source_bonus + view_bonus

def _select_units(text: str, anchor: set[str], budget: int, protected: bool = False) -> str:
    text = str(text or "")
    if len(text) <= budget:
        return text
    units = [u.strip() for u in SENTENCE.split(text) if u and u.strip()]
    if not units:
        return text[:budget]

    scored = []
    for i,u in enumerate(units):
        base = _unit_score(u, anchor)
        # preserve beginnings/endings modestly; do not treat position as truth
        position = 0.20 if i == 0 else (0.10 if i == len(units)-1 else 0.0)
        protection = 0.45 if protected and (STRUCTURAL.search(u) or DIVERGENCE.search(u)) else 0.0
        scored.append((base + position + protection, i, u))

    chosen: list[tuple[int,str]] = []
    chars = 0

    # Always preserve first unit if it fits.
    first = units[0]
    if len(first) <= budget:
        chosen.append((0,first)); chars += len(first) + 1

    for score,i,u in sorted(scored, key=lambda x:(-x[0], x[1])):
        if any(i == ci for ci,_ in chosen):
            continue
        redundancy = max((_jaccard(u, cu) for _,cu in chosen), default=0.0)
        adjusted = score - 1.35*redundancy
        if adjusted <= 0 and chars > budget*0.55:
            continue
        cost = len(u) + 1
        if chars + cost <= budget:
            chosen.append((i,u)); chars += cost
        if chars >= budget*0.94:
            break

    chosen.sort(key=lambda x:x[0])
    out = " ".join(u for _,u in chosen).strip()
    return out[:budget]

def _compact_metadata(md: Any) -> Any:
    if not isinstance(md, dict):
        return md if isinstance(md,(str,int,float,bool,type(None))) else None
    keep = {}
    for k,v in md.items():
        if k in VIEW_KEYS or k in ID_KEYS or k in ("title","url","date","created_at","timestamp","author","layer","visibility"):
            if isinstance(v, (str,int,float,bool,type(None))):
                keep[k] = v if not isinstance(v,str) else v[:512]
            elif isinstance(v,(list,tuple)) and len(v) <= 20:
                keep[k] = [str(x)[:256] for x in v]
    return keep

def _compact_hit(d: dict, idx: int, anchor: set[str], budget: int) -> dict:
    src = _source_id(d, idx)
    views = _explicit_views(d)
    text_key, text = _text_from_hit(d)
    protected = bool(views) or bool(DIVERGENCE.search(text or ""))
    selected = _select_units(text, anchor, budget, protected=protected)

    out = {}
    # Keep identifiers/provenance/short scalars. Avoid copying giant opaque payloads.
    for k,v in d.items():
        if k == "metadata":
            cm = _compact_metadata(v)
            if cm not in (None,{},[]):
                out[k] = cm
        elif k in TEXT_KEYS:
            continue
        elif isinstance(v,(int,float,bool,type(None))):
            out[k] = v
        elif isinstance(v,str) and len(v) <= 512:
            out[k] = v
        elif k in VIEW_KEYS or k in ID_KEYS:
            out[k] = str(v)[:512]

    # Preserve the provider's text key when possible.
    plain_key = text_key.split(".",1)[-1] if text_key.startswith("metadata.") else text_key
    if text_key.startswith("metadata."):
        out.setdefault("metadata", {})
        if isinstance(out["metadata"], dict):
            out["metadata"][plain_key] = selected
        else:
            out["text"] = selected
    else:
        out[text_key if text_key else "text"] = selected

    # Ensure stable source identity survives compression.
    if not any(k in out for k in ID_KEYS):
        out["source_id"] = src
    return out

def distill(question: str, hits: Any, policy: dict | None = None) -> dict:
    p = dict(_load_policy() if policy is None else policy)
    original_question = str(question or "")
    hit_list = list(hits or [])
    dicts = [_as_dict(h) for h in hit_list]
    anchor = _anchor_terms(original_question)

    sources_before = [_source_id(d,i) for i,d in enumerate(dicts)]
    views_before = set()
    for d in dicts:
        views_before |= _explicit_views(d)

    q_budget = int(p["question_budget_chars"])
    e_budget = int(p["evidence_budget_chars"])
    min_floor = int(p["min_chars_per_source"])
    max_cap = int(p["max_chars_per_source"])

    q_distilled = _select_units(original_question, anchor, q_budget, protected=True)

    n = max(1, len(dicts))
    per = max(min_floor, min(max_cap, e_budget // n))
    compact = [_compact_hit(d,i,anchor,per) for i,d in enumerate(dicts)]

    sources_after = [_source_id(d,i) for i,d in enumerate(compact)]
    views_after = set()
    for d in compact:
        views_after |= _explicit_views(d)

    before_hits_chars = len(json.dumps(dicts, ensure_ascii=False, default=str))
    after_hits_chars = len(json.dumps(compact, ensure_ascii=False, default=str))
    before_total = len(original_question) + before_hits_chars
    after_total = len(q_distilled) + after_hits_chars

    source_coverage = (
        len(set(sources_before) & set(sources_after)) / max(1, len(set(sources_before)))
    )
    view_coverage = (
        len(views_before & views_after) / max(1, len(views_before))
        if views_before else 1.0
    )
    reduction = 1.0 - (after_total / max(1,before_total))

    gate = (
        source_coverage >= 1.0
        and view_coverage >= 1.0
        and len(compact) == len(dicts)
        and reduction >= float(p["min_total_reduction_ratio_for_candidate"])
        and len(q_distilled.strip()) > 0
    )

    metrics = {
        "schema":"milk.cognitive_context_distillation.v1",
        "mode":p.get("mode","SHADOW"),
        "original_question_chars":len(original_question),
        "distilled_question_chars":len(q_distilled),
        "original_hits_chars":before_hits_chars,
        "distilled_hits_chars":after_hits_chars,
        "original_total_chars":before_total,
        "distilled_total_chars":after_total,
        "reduction_ratio":round(reduction,6),
        "hit_count_before":len(dicts),
        "hit_count_after":len(compact),
        "source_count_before":len(set(sources_before)),
        "source_count_after":len(set(sources_after)),
        "source_coverage":round(source_coverage,6),
        "explicit_view_count_before":len(views_before),
        "explicit_view_count_after":len(views_after),
        "explicit_view_coverage":round(view_coverage,6),
        "candidate_gate":bool(gate),
        "question_changed":q_distilled != original_question,
        "membership_changed":len(compact) != len(dicts),
        "sensitive_attribute_inference":False,
        "objective":"relevance + provenance/source coverage + explicit-view coverage + divergence - redundancy",
        "invariants":[
            "ALL_RETRIEVED_SOURCES_REPRESENTED",
            "ALL_EXPLICIT_VIEWS_REPRESENTED",
            "NO_SENSITIVE_ATTRIBUTE_INFERENCE",
            "NO_RETRIEVAL_MEMBERSHIP_MUTATION",
            "DISSENT_PRESERVED_BEFORE_SYNTHESIS",
        ],
    }
    return {
        "question":q_distilled,
        "hits":compact,
        "metrics":metrics,
    }

def get_state(adapter) -> dict:
    with _LOCK:
        return copy.deepcopy(_STATE.get(id(adapter), {}))

def install_local_adapter(LocalAdapter):
    marker = "_milk_cognitive_context_distillation_v1"
    if getattr(LocalAdapter, marker, False):
        return
    original = LocalAdapter.grounded_answer

    def wrapped(self, question, hits, *args, **kwargs):
        # Do not compact or rewrite a declared silent expression.
        if kwargs.get("expression_state") is not None:
            return original(self, question, hits, *args, **kwargs)
        proposal = distill(question, hits)
        metrics = proposal["metrics"]
        policy = _load_policy()
        mode = str(policy.get("mode","SHADOW")).upper()
        use_candidate = mode == "ACTIVE_BOUNDED" and metrics.get("candidate_gate") is True

        with _LOCK:
            _STATE[id(self)] = {
                **metrics,
                "effective_mode":mode,
                "candidate_applied":bool(use_candidate),
            }

        if use_candidate:
            return original(self, proposal["question"], proposal["hits"], *args, **kwargs)
        return original(self, question, hits, *args, **kwargs)

    LocalAdapter.grounded_answer = wrapped
    setattr(LocalAdapter, marker, True)

# === MAIS PRIMACY SHADOW BRIDGE V18 ===
def mais_primacy_shadow_review_v18(event):
    """Optional MAIS shadow review. Default runtime behavior is unchanged."""
    from milk_ai.mais_runtime_activation_contract_v16 import enabled as _mais_enabled
    if not _mais_enabled():
        return {
            "decision": "BYPASS_DISABLED",
            "shadow_enabled": False,
            "production_authority": False
        }
    from milk_ai.mais_runtime_shadow_service_v16 import review as _mais_review
    return _mais_review(event)
# === END MAIS PRIMACY SHADOW BRIDGE V18 ===
