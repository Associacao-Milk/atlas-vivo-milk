from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class SourceSpec:
    id: str
    authority: str
    base: str
    protocols: tuple[str,...]
    domains: tuple[str,...]
    status: str

class TerritorialSourceRegistry:
    def __init__(self, rows):
        self._rows={r['id']:r for r in rows}
    def get(self, source_id):
        return self._rows.get(source_id)
    def for_domain(self, domain):
        return [r for r in self._rows.values() if domain in r.get('domains',[])]
    def ids(self):
        return sorted(self._rows)
