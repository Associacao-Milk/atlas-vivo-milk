"""MILK — Territorial Interoperability Store.

Restricted institutional/contact layer for future governed interoperability.
No contact or exact geometry is exposed by public projections.
"""

from __future__ import annotations
import json
import re
import unicodedata
from pathlib import Path


class TerritorialInteroperabilityStore:
    marker = "TERRITORIAL_INTEROPERABILITY_V1"

    def __init__(self, root: Path):
        self.root = Path(root)
        self.private = self.root / "state" / "territory_private" / "interoperability"
        self.public = self.root / "state" / "territory_public"
        self.summary = self._load(self.private / "SUMMARY.json")
        self.juntas = self._load(self.private / "juntas_full_3248.json")
        self.camaras = self._load(self.private / "camaras_full_220.json")
        self.festas = self._load(self.private / "festas_active_unique_677.json")

    @staticmethod
    def _load(path):
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))

    @staticmethod
    def _norm(value):
        text = unicodedata.normalize("NFKD", str(value or "").casefold())
        return "".join(c for c in text if not unicodedata.combining(c))

    def stats(self):
        return dict(self.summary["layers"])

    def junta_by_ine(self, code):
        target = str(code or "").strip()
        for row in self.juntas:
            if str(row.get("código INE") or "").strip() == target:
                return row
        return None

    def search_juntas(self, query, limit=20):
        q = self._norm(query)
        out = []
        for row in self.juntas:
            hay = self._norm(
                " ".join([
                    str(row.get("nome da junta") or ""),
                    str(row.get("município") or ""),
                    str(row.get("localidade") or ""),
                ])
            )
            if q and q in hay:
                out.append(row)
                if len(out) >= limit:
                    break
        return out

    def search_festas(self, query, limit=20):
        q = self._norm(query)
        out = []
        for row in self.festas:
            hay = self._norm(
                " ".join([
                    str(row.get("título") or ""),
                    str(row.get("freguesia") or ""),
                    str(row.get("município") or ""),
                    str(row.get("responsáveis") or ""),
                ])
            )
            if q and q in hay:
                out.append(row)
                if len(out) >= limit:
                    break
        return out

    def public_projection(self):
        return self._load(
            self.public / "festas_public_sanitized_677.json"
        )

    def internal_contact_bundle_for_festival(self, festival_id):
        for row in self.festas:
            if str(row.get("id") or "") == str(festival_id):
                return {
                    "festival_id": row.get("id"),
                    "title": row.get("título"),
                    "junta": {
                        "name": row.get("junta — nome"),
                        "email": row.get("junta — email"),
                        "phone": row.get("junta — telefone"),
                    },
                    "camara": {
                        "email": row.get("câmara — email"),
                        "phone": row.get("câmara — telefone"),
                    },
                    "organizer": {
                        "type": row.get(
                            "tipo de organizador (junta/comissão/câmara/associação/paróquia/outro)"
                        ),
                        "contact": row.get("contacto do organizador (email/tel)"),
                    },
                    "visibility": "RESTRICTED_INTERNAL",
                    "automatic_outreach": False,
                }
        return None
