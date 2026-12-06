"""Read-only MatrizPCI reference check for MILK, separate from the Atlas app.

An authorial source, a local draft, a portal submission, and an entry in the
national inventory are different states. This module cannot promote one into
another. It never contacts the portal, submits a form, or publishes material.
"""

from __future__ import annotations

from hashlib import sha256
import json
import re
from typing import Any
from urllib.parse import urlparse


SCHEMA = "milk.reference.matrizpci.local-review.v1"
PORTAL = "https://matrizpci.patrimoniocultural.gov.pt/pt-PT/InventarioNacional/Index"
_INPCI_ID = re.compile(r"^INPCI_\d{4}_\d{3,}$", re.ASCII)


def _nonblank(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _official_record_url(value: Any) -> bool:
    if not _nonblank(value):
        return False
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError:
        return False
    path = parsed.path.lower()
    return (parsed.scheme == "https"
            and parsed.hostname == "matrizpci.patrimoniocultural.gov.pt"
            and port in (None, 443)
            and (path.startswith("/pt-pt/inventarionacional/detalheficha/")
                 or path.startswith("/inventarionacional/detalheficha/")))


def inspect_matrizpci_candidate(source: dict[str, Any]) -> dict[str, Any]:
    """Assess claim boundaries while retaining the caller's source unchanged."""
    if not isinstance(source, dict):
        raise ValueError("MatrizPCI candidate must be a JSON object")
    encoded = json.dumps(source, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    findings: list[dict[str, str]] = []

    def finding(code: str, detail: str) -> None:
        findings.append({"code": code, "detail": detail})

    if source.get("conforme_unesco_2003") is True:
        finding("UNESCO_CONFORMITY_SELF_DECLARED",
                "A local boolean cannot establish conformity with UNESCO 2003")
    if source.get("estado_salvaguarda") == "em_inventariacao":
        finding("INVENTORY_PROCESS_SELF_DECLARED",
                "A draft label is not proof of a formal MatrizPCI procedure")
    if not _nonblank(source.get("comunidade_detentora")):
        finding("COMMUNITY_CONTEXT_UNDOCUMENTED",
                "No community statement is documented here; no absence or silence is inferred")
    if not _nonblank(source.get("designacao")):
        finding("DESIGNATION_UNDOCUMENTED", "A working designation was not supplied")

    record_id = source.get("numero_inventario")
    if record_id is not None and (not isinstance(record_id, str) or not _INPCI_ID.fullmatch(record_id)):
        finding("INVENTORY_ID_FORMAT_UNVERIFIED", "Inventory identifier format is not recognized")
    record_url = source.get("url_ficha_matrizpci")
    if record_url is not None and not _official_record_url(record_url):
        finding("OFFICIAL_RECORD_URL_UNVERIFIED", "Record URL is not an exact MatrizPCI detail URL")
    if _nonblank(record_id) or _nonblank(record_url):
        finding("OFFICIAL_RECORD_NOT_FETCHED",
                "A supplied identifier or URL has not been checked against the portal")

    return {
        "schema": SCHEMA,
        "source_sha256": sha256(encoded).hexdigest(),
        "source_retained_by_caller": True,
        "source_fields_preserved_by_checker": list(source.keys()),
        "reference_portal": PORTAL,
        "state": "LOCAL_CANDIDATE_UNVERIFIED",
        "institutional_registration_verified": False,
        "formal_submission_performed": False,
        "community_participation_verified": False,
        "unesco_conformity_verified": False,
        "publication_authorized": False,
        "external_network_used": False,
        "findings": findings,
    }
