from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


CONTRACT_PATH = Path(__file__).with_name("reference_constellation_contract.json")
EXPANSION_PATH = Path(__file__).with_name("reference_constellation_expansion_20260829.json")


class ReferenceConstellationError(ValueError):
    pass


def _normalise(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def load_contract(
    path: Path = CONTRACT_PATH,
    expansion_path: Optional[Path] = None,
) -> Dict[str, Any]:
    contract = json.loads(path.read_text(encoding="utf-8"))
    required = {"contract_id", "selection", "references", "output_rules", "invariants"}
    missing = sorted(required - set(contract))
    if missing:
        raise ReferenceConstellationError("missing contract fields: " + ", ".join(missing))

    if expansion_path is None and path == CONTRACT_PATH and EXPANSION_PATH.exists():
        expansion_path = EXPANSION_PATH

    if expansion_path is not None and expansion_path.exists():
        expansion = json.loads(expansion_path.read_text(encoding="utf-8"))
        remove_ids = {str(item) for item in expansion.get("remove_reference_ids", [])}
        references = [
            item for item in contract["references"]
            if item.get("id") not in remove_ids
        ]
        existing = {item.get("id") for item in references}
        for item in expansion.get("references", []):
            ref_id = item.get("id")
            if not ref_id:
                raise ReferenceConstellationError("expansion reference missing id")
            if ref_id in existing:
                references = [ref for ref in references if ref.get("id") != ref_id]
            references.append(item)
            existing.add(ref_id)
        contract["references"] = references
        contract["expansion_ids"] = [expansion.get("expansion_id")]

    return contract


class ReferenceConstellation:
    """Select operational reference lenses without turning authors into personas.

    The constellation works on explicit action signals and temporal state. It does
    not infer a person's identity, psychology, tastes or protected attributes.
    References may be authors, artists, philosophers or movements, and may carry
    work-specific lenses. The engine returns conceptual vectors only; it never
    produces quotations or style-imitation instructions.
    """

    def __init__(
        self,
        contract_path: Path = CONTRACT_PATH,
        expansion_path: Optional[Path] = None,
    ) -> None:
        self.contract = load_contract(contract_path, expansion_path=expansion_path)
        self.references = {item["id"]: item for item in self.contract["references"]}
        self.max_lenses = int(self.contract["selection"]["max_active_lenses_per_action"])
        self.core_ids = list(self.contract["selection"]["core_reference_ids"])

        for ref_id in self.core_ids:
            if ref_id not in self.references:
                raise ReferenceConstellationError(f"unknown core reference: {ref_id}")
            if self.references[ref_id].get("status") != "active":
                raise ReferenceConstellationError(f"inactive core reference: {ref_id}")

    @staticmethod
    def _temporal_signals(unexpected_state: Optional[str]) -> Set[str]:
        state = str(unexpected_state or "").strip()
        if state == "deviation_from_explicit_horizon":
            return {"inesperado", "desvio", "acontecimento", "instante"}
        if state == "within_explicit_horizon":
            return {"continuidade", "reconhecimento", "horizonte"}
        if state == "not_assessed":
            return {"horizonte", "agora"}
        return set()

    @staticmethod
    def _match_works(ref: Dict[str, Any], signals: Set[str]) -> List[Dict[str, Any]]:
        matched: List[Dict[str, Any]] = []
        for work in ref.get("works", []) or []:
            work_signals = {_normalise(item) for item in work.get("signals", []) if _normalise(item)}
            overlap = sorted(work_signals & signals)
            if overlap:
                matched.append({
                    "work_id": work.get("id"),
                    "title": work.get("title"),
                    "matched_signals": overlap,
                    "vectors": list(work.get("vectors", [])),
                })
        return matched

    def orient(
        self,
        *,
        operation: str,
        signals: Optional[Iterable[str]] = None,
        unexpected_state: Optional[str] = None,
    ) -> Dict[str, Any]:
        explicit_signals = {_normalise(item) for item in (signals or []) if _normalise(item)}
        temporal_signals = {_normalise(item) for item in self._temporal_signals(unexpected_state)}
        operation_signal = _normalise(operation)
        all_signals = set(explicit_signals) | set(temporal_signals)
        if operation_signal:
            all_signals.add(operation_signal)

        scored: List[Tuple[int, str]] = []
        match_map: Dict[str, Dict[str, Any]] = {}
        for ref_id, ref in self.references.items():
            if ref_id in self.core_ids or ref.get("status") != "active":
                continue
            ref_signals = {_normalise(item) for item in ref.get("signals", []) if _normalise(item)}
            ref_matches = sorted(ref_signals & all_signals)
            work_matches = self._match_works(ref, all_signals)
            score = len(ref_matches) + sum(len(item["matched_signals"]) for item in work_matches)
            if score:
                scored.append((score, ref_id))
                match_map[ref_id] = {
                    "matched_signals": ref_matches,
                    "matched_works": work_matches,
                }

        scored.sort(key=lambda item: (-item[0], item[1]))
        selected_ids = list(self.core_ids)
        for _, ref_id in scored:
            if len(selected_ids) >= self.max_lenses:
                break
            selected_ids.append(ref_id)

        selected = []
        for ref_id in selected_ids:
            ref = self.references[ref_id]
            match = match_map.get(ref_id, {"matched_signals": [], "matched_works": []})
            selected.append(
                {
                    "reference_id": ref_id,
                    "name": ref.get("canonical_name") or ref.get("literal_label"),
                    "kind": ref.get("kind", "reference"),
                    "mode": "operational_lens",
                    "vectors": list(ref.get("vectors", [])),
                    "matched_signals": list(match["matched_signals"]),
                    "matched_works": list(match["matched_works"]),
                    "quotation": None,
                    "style_instruction": None,
                }
            )

        unresolved = [
            ref.get("literal_label")
            for ref in self.references.values()
            if ref.get("status") != "active"
        ]

        return {
            "contract_id": self.contract["contract_id"],
            "expansion_ids": list(self.contract.get("expansion_ids", [])),
            "operation": str(operation),
            "signal_basis": {
                "explicit": sorted(explicit_signals),
                "temporal": sorted(temporal_signals),
                "personal_profile_used": False,
            },
            "selected_lenses": selected,
            "unresolved_labels_inactive": unresolved,
            "rules": {
                "style_imitation": False,
                "persona_emulation": False,
                "quote_generation": False,
                "authorial_substitution": False,
                "psychological_inference": False,
                "automatic_publication": False,
                "milk_voice_preserved": True,
                "interpretation_closure_forbidden": True,
            },
        }
