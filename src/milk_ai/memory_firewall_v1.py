from __future__ import annotations

STATES = ("UNTRUSTED", "OBSERVED", "ADVISORY", "CORROBORATED", "COMMITTED", "QUARANTINED")

_ALLOWED = {
    "UNTRUSTED": {"OBSERVED", "QUARANTINED"},
    "OBSERVED": {"ADVISORY", "QUARANTINED"},
    "ADVISORY": {"CORROBORATED", "QUARANTINED"},
    "CORROBORATED": {"COMMITTED", "QUARANTINED"},
    "COMMITTED": {"QUARANTINED"},
    "QUARANTINED": set(),
}

def can_transition(source: str, target: str) -> bool:
    return target in _ALLOWED.get(source, set())

def classify_memory(*, provenance_present: bool, corroborated: bool, human_approved: bool, suspicious: bool=False) -> str:
    if suspicious:
        return "QUARANTINED"
    if human_approved and corroborated and provenance_present:
        return "COMMITTED"
    if corroborated and provenance_present:
        return "CORROBORATED"
    if provenance_present:
        return "ADVISORY"
    return "OBSERVED"
