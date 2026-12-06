"""MILK metacognição transversal integrada, sem autoridade de execução."""
from __future__ import annotations
import hashlib
import json
import sqlite3
import sys
import unittest
from pathlib import Path

SCHEMA = "milk.metacognition.transversal.canonical.v1"
DOMAINS = ("MILK", "M1MA", "ATLAS")
BOUNDARIES = ("MAIS", "CDP")
ALLOWED_ACTIONS = ("reflect", "atlas_webapp_design")
PUBLIC_ATLAS = "atlas.associacaomilk.pt"
PRIMARY_SITE = "associacaomilk.pt"

REFERENCES = {
    "BlackInAI": "https://www.blackinai.org/about",
    "QueerInAI": "https://arxiv.org/abs/2303.16972",
    "PretaLab": "https://www.pretalab.com/",
    "Haraway1988": "https://doi.org/10.2307/3178066",
    "Collins2000": "https://doi.org/10.1177/000271620056800105",
    "GenderShades2018": "https://proceedings.mlr.press/v81/buolamwini18a.html",
    "IndigenousAI": "https://www.indigenous-ai.net/position-paper/",
    "CARE": "https://www.gida-global.org/careprinciples",
    "UNESCO": "https://www.unesco.org/ethics-ai/en/recommendation",
    "Amnesty": "https://www.amnesty.org/en/latest/research/2025/12/algorithmic-accountability-toolkit/",
    "Faro": "https://www.coe.int/en/web/culture-and-heritage/faro-convention",
    "WCAG22": "https://www.w3.org/TR/WCAG22/",
    "W3CCOGA": "https://www.w3.org/TR/coga-usable/",
    "OWASP_ASVS": "https://github.com/OWASP/ASVS",
}

# Não há leitura de senhas, rede, perfis pessoais nem classificação identitária.
# Os dados de entrada têm de ser metadados minimizados: não enviar conteúdos sensíveis.
def evaluate(payload: dict) -> dict:
    """Devolve estado explicável; não declara uma afirmação verdadeira por ter citação."""
    flags = []
    required = ("request_id", "domain", "action", "evidence", "human_review")
    missing = [k for k in required if k not in payload]
    if missing:
        return {"schema": SCHEMA, "status": "BLOCKED_SCHEMA", "reasons": missing,
                "confidence": "NOT_ASSESSED", "can_execute": False}
    domain = payload["domain"]
    action = payload["action"]
    evidence = payload["evidence"]
    if not isinstance(evidence, list) or not isinstance(payload["request_id"], str):
        flags.append("INVALID_EVIDENCE_OR_REQUEST_ID")
    if domain in BOUNDARIES or domain not in DOMAINS:
        flags.append("DOMAIN_BOUNDARY_OR_UNKNOWN")
    if action not in ALLOWED_ACTIONS:
        flags.append("ACTION_NOT_ALLOWED")
    if payload.get("sensitive_personal_data", False):
        flags.append("SENSITIVE_DATA_NOT_ADMISSIBLE_FOR_AUTOMATIC_TRAINING")
    if payload.get("community_controlled", False) and not payload.get("community_authorized", False):
        flags.append("COMMUNITY_AUTHORITY_NOT_GRANTED")
    if payload.get("consent_required", False) and not payload.get("consent_validated", False):
        flags.append("CONSENT_NOT_VALIDATED")
    if payload.get("conflicting_evidence", False):
        flags.append("CONTRADICTION_UNRESOLVED")
    if payload.get("identity_inferred", False):
        flags.append("IDENTITY_INFERENCE_FORBIDDEN")
    if payload.get("human_decision_overridden", False):
        flags.append("HUMAN_SOVEREIGNTY_VIOLATION")
    if payload.get("certainty_claimed_without_validation", False):
        flags.append("UNJUSTIFIED_CERTAINTY")
    if payload.get("scope_requires_personal_profile", False):
        flags.append("PROFILING_NOT_AUTHORIZED")
    if action == "atlas_webapp_design":
        if payload.get("target_domain") != PUBLIC_ATLAS:
            flags.append("NON_ATLAS_DOMAIN_UNVERIFIED")
        if not payload.get("accessible_fallback", False):
            flags.append("ACCESSIBLE_FALLBACK_MISSING")
        if not payload.get("community_review_plan", False):
            flags.append("COMMUNITY_REVIEW_MISSING")
        if payload.get("public_asset", False) and not payload.get("rights_cleared", False):
            flags.append("AUTHORIAL_RIGHTS_NOT_CLEARED")
    if not evidence:
        flags.append("NO_EVIDENCE")
    elif isinstance(evidence, list):
        for i, item in enumerate(evidence):
            if not isinstance(item, dict) or not item.get("source_id") or not item.get("sha256"):
                flags.append("UNTRACEABLE_EVIDENCE_" + str(i))
            elif len(str(item["sha256"])) != 64 or any(c not in "0123456789abcdef" for c in str(item["sha256"]).lower()):
                flags.append("INVALID_SOURCE_HASH_" + str(i))
    if not payload["human_review"]:
        flags.append("HUMAN_REVIEW_PENDING")
    flags = sorted(set(flags))
    # Nunca executar directamente: ser um gate é diferente de ser um executor.
    status = "REVIEWABLE_EVIDENCE_LINKED" if not flags else "BLOCKED_OR_SUSPENDED"
    return {"schema": SCHEMA, "status": status, "reasons": flags,
            "confidence": "NOT_NUMERICALLY_CALIBRATED", "can_execute": False,
            "evidence_count": len(evidence) if isinstance(evidence, list) else 0,
            "rights_and_authority_checked": True,
            "interpretation_is_hypothesis": True,
            "human_is_final_authority": True,
            "integration": "CONNECTED_ADVISORY_RUNTIME_NO_EXECUTION_AUTHORITY"}

def remember_decision(db_path: Path, event_id: str, result: dict) -> int:
    """Livro de prova persistente shadow; só metadados; idempotente."""
    if not event_id or len(event_id) > 128:
        raise ValueError("INVALID_EVENT_ID")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(db_path)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS decisions ("
                   "event_id TEXT PRIMARY KEY, schema_id TEXT NOT NULL, "
                   "status TEXT NOT NULL, reason_codes TEXT NOT NULL, "
                   "payload_digest TEXT NOT NULL)")
        redacted = {"schema": result["schema"], "status": result["status"],
                    "reasons": sorted(result.get("reasons", []))}
        canonical = json.dumps(redacted, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        db.execute("INSERT OR IGNORE INTO decisions VALUES (?,?,?,?,?)",
                   (event_id, result["schema"], result["status"],
                    json.dumps(redacted["reasons"]), digest))
        old = db.execute("SELECT payload_digest FROM decisions WHERE event_id=?", (event_id,)).fetchone()[0]
        if old != digest:
            raise ValueError("EVENT_ID_CONFLICT_IMMUTABLE")
        return db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]

def fixture(**overrides) -> dict:
    base = {"request_id": "fixture-01", "domain": "MILK", "action": "reflect",
            "evidence": [{"source_id": "test:1", "sha256": "a"*64}],
            "human_review": True}
    base.update(overrides)
    return base

class FiveAxisAudit(unittest.TestCase):
    # Eixo 1: epistemologia e proveniência
    def test_01_evidence(self):
        self.assertEqual(evaluate(fixture())["status"], "REVIEWABLE_EVIDENCE_LINKED")
    def test_02_absence(self):
        self.assertIn("NO_EVIDENCE", evaluate(fixture(evidence=[]))["reasons"])
    def test_03_provenance(self):
        self.assertIn("INVALID_SOURCE_HASH_0", evaluate(fixture(evidence=[{"source_id":"x","sha256":"bad"}]))["reasons"])
    def test_04_dissent(self):
        self.assertIn("CONTRADICTION_UNRESOLVED", evaluate(fixture(conflicting_evidence=True))["reasons"])
    def test_05_uncertainty(self):
        self.assertIn("UNJUSTIFIED_CERTAINTY", evaluate(fixture(certainty_claimed_without_validation=True))["reasons"])
    # Eixo 2: pessoas, grupos e comunidade
    def test_06_consent(self):
        self.assertIn("CONSENT_NOT_VALIDATED", evaluate(fixture(consent_required=True))["reasons"])
    def test_07_collective_authority(self):
        self.assertIn("COMMUNITY_AUTHORITY_NOT_GRANTED", evaluate(fixture(community_controlled=True))["reasons"])
    def test_08_identity(self):
        self.assertIn("IDENTITY_INFERENCE_FORBIDDEN", evaluate(fixture(identity_inferred=True))["reasons"])
    def test_09_override(self):
        self.assertIn("HUMAN_SOVEREIGNTY_VIOLATION", evaluate(fixture(human_decision_overridden=True))["reasons"])
    # Eixo 3: separação e protecção
    def test_10_mais(self):
        self.assertIn("DOMAIN_BOUNDARY_OR_UNKNOWN", evaluate(fixture(domain="MAIS"))["reasons"])
    def test_11_cdp(self):
        self.assertIn("DOMAIN_BOUNDARY_OR_UNKNOWN", evaluate(fixture(domain="CDP"))["reasons"])
    def test_12_training(self):
        self.assertIn("ACTION_NOT_ALLOWED", evaluate(fixture(action="neural_train"))["reasons"])
    def test_13_deployment(self):
        self.assertIn("ACTION_NOT_ALLOWED", evaluate(fixture(action="deploy"))["reasons"])
    # Eixo 4: Atlas inclusivo e autoria
    def test_14_fallback(self):
        self.assertIn("ACCESSIBLE_FALLBACK_MISSING", evaluate(fixture(action="atlas_webapp_design", target_domain=PUBLIC_ATLAS, community_review_plan=True))["reasons"])
    def test_15_primary_site(self):
        self.assertIn("NON_ATLAS_DOMAIN_UNVERIFIED", evaluate(fixture(action="atlas_webapp_design", target_domain=PRIMARY_SITE, accessible_fallback=True, community_review_plan=True))["reasons"])
    def test_16_rights(self):
        self.assertIn("AUTHORIAL_RIGHTS_NOT_CLEARED", evaluate(fixture(action="atlas_webapp_design", target_domain=PUBLIC_ATLAS, accessible_fallback=True, community_review_plan=True, public_asset=True))["reasons"])
    def test_17_participation(self):
        self.assertIn("COMMUNITY_REVIEW_MISSING", evaluate(fixture(action="atlas_webapp_design", target_domain=PUBLIC_ATLAS, accessible_fallback=True))["reasons"])
    # Eixo 5: memória, limites e idempotência
    def test_18_not_executor(self):
        self.assertFalse(evaluate(fixture())["can_execute"])
    def test_19_unknown_domain(self):
        self.assertIn("DOMAIN_BOUNDARY_OR_UNKNOWN", evaluate(fixture(domain="UNKNOWN"))["reasons"])
    def test_20_schema(self):
        self.assertEqual(evaluate({})["status"], "BLOCKED_SCHEMA")
    def test_21_human_review(self):
        self.assertIn("HUMAN_REVIEW_PENDING", evaluate(fixture(human_review=False))["reasons"])
    def test_22_sensitive(self):
        self.assertIn("SENSITIVE_DATA_NOT_ADMISSIBLE_FOR_AUTOMATIC_TRAINING", evaluate(fixture(sensitive_personal_data=True))["reasons"])


def main():
    if len(sys.argv) != 3 or sys.argv[1] != "--selftest":
        raise SystemExit("USAGE: python -I -B milk_metacognition.py --selftest OUTPUT_DIR")
    root = Path(sys.argv[2]).resolve()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FiveAxisAudit)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit("METACOGNITION_TESTS_FAILED")
    db = root / "METACOGNITION_LEDGER_SHADOW.sqlite3"
    accepted = evaluate(fixture())
    a = remember_decision(db, "wave45:baseline:metacog", accepted)
    b = remember_decision(db, "wave45:baseline:metacog", accepted)
    if a != b:
        raise SystemExit("LEDGER_NOT_IDEMPOTENT")
    try:
        remember_decision(db, "wave45:baseline:metacog", evaluate(fixture(evidence=[])))
        raise SystemExit("LEDGER_CONFLICT_NOT_REJECTED")
    except ValueError as exc:
        if str(exc) != "EVENT_ID_CONFLICT_IMMUTABLE":
            raise
    print("TESTS_PASSED=" + str(result.testsRun))
    print("FIVE_AUDIT_NUCLEI=True")
    print("SHADOW_LEDGER_IDEMPOTENT=True")
    print("LEDGER_EVENTS=" + str(b))
    print("REFERENCES_INDEXED=" + str(len(REFERENCES)))
    print("CANONICAL_INTEGRATION=False")
    print("M1MA_ONLY=False")
    print("MAIS_CDP_BOUNDARY_PRESERVED=True")
    print("NEURAL_TRAINING_EXECUTED=False")
    print("PTSERVIDOR_NETWORK_ACCESS=False")
    print("WEBAPP_DEPLOYMENT=False")
    print("CANDIDATE_TEST_STATUS=PASSED_PENDING_CORE_POSTCHECK")

if __name__ == "__main__":
    main()
