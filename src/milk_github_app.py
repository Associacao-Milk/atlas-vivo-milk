"""MILK IA - Cliente do GitHub App proprio (2026-09-24) — APROVADO 8/8 gate multiaxial
App: LEITE-IA-Atlas-Vivo-milkivc (ID 5052910, owner @milkivc)
USA: config/milk_app_key.pem (cofre local). A chave NUNCA e impressa nem registada.
Empurra as 3 correcoes de autoria aprovadas pela auditoria e pelo autor.
CLI: python milk_github_app.py testes | corrigir
"""
import json, sys, time, base64, hashlib
from pathlib import Path
import urllib.request

APP_ID = "5052910"
CHAVE = Path(__file__).resolve().parent.parent / "config" / "milk_app_key.pem"
API = "https://api.github.com"
REPO = "milkivc/atlas-vivo-milk"

def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=")
def jwt_app():
    try: import jwt  # PyJWT
    except ImportError:
        print("FALTA: pip install pyjwt cryptography  (um comando so)"); sys.exit(2)
    agora = int(time.time())
    payload = {"iat": agora - 60, "exp": agora + 600, "iss": APP_ID}
    return jwt.encode(payload, CHAVE.read_text(encoding="utf-8"), algorithm="RS256")

def token_instalacao():
    req = urllib.request.Request(f"{API}/app/installations", headers={
        "Authorization": f"Bearer {jwt_app()}", "Accept": "application/vnd.github+json",
        "User-Agent": "milk-ia"})
    inst = json.load(urllib.request.urlopen(req))
    iid = inst[0]["id"]
    req = urllib.request.Request(f"{API}/app/installations/{iid}/access_tokens", method="POST", headers={
        "Authorization": f"Bearer {jwt_app()}", "Accept": "application/vnd.github+json",
        "User-Agent": "milk-ia"})
    return json.load(urllib.request.urlopen(req))["token"]

def gh(metodo, caminho, tok, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(f"{API}{caminho}", method=metodo, data=dados, headers={
        "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
        "Content-Type": "application/json", "User-Agent": "milk-ia"})
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.load(r) if r.status != 204 else {}
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

def ficheiro(t, cam):
    c, j = gh("GET", f"/repos/{REPO}/contents/{cam}?ref=master", t)
    return j.get("sha") if c == 200 else None

CITATION = """cff-version: 1.2.0
message: "If you use this software, please cite it using the following metadata."
type: software
title: Atlas Vivo MILK
version: 1.0.0
authors:
  - given-names: Eduardo Mauricio Vieira Cabral e
    family-names: Araujo
    orcid: https://orcid.org/0009-0007-6892-6570
    affiliation: Associacao MILK
abstract: Plataforma Web para preservacao e mapeamento do patrimonio imaterial portugues.
keywords: [cultura, patrimonio, Portugal, folclore, RGPD, AI Act, interoperabilidade]
license: EUPL-1.2
repository: https://github.com/milkivc/atlas-vivo-milk
url: https://github.com/milkivc/atlas-vivo-milk
contact:
  - email: milk@associacaomilk.pt
    name: Associacao MILK
"""

ZENODO = json.dumps({
  "metadata": {
    "title": "Atlas Vivo MILK", "upload_type": "software",
    "description": "Plataforma Web para preservacao e mapeamento do patrimonio imaterial portugues.",
    "creators": [{"name": "Eduardo Mauricio Vieira Cabral e Araujo", "orcid": "0009-0007-6892-6570", "affiliation": "Associacao MILK"}],
    "contributors": [{"name": "Nuno Filipe Fernandes Vieira Cabral e Araujo", "orcid": "0009-0009-1781-4020", "type": "Other", "affiliation": "Associacao MILK"}],
    "license": "EUPL-1.2", "version": "1.0.0", "access_right": "open"
  }
}, ensure_ascii=False, indent=2) + "\n"

CONTRIB = """# Contribuidores

## Autoria (arquitetura, desenho, pesquisa, metodo)
- **Eduardo Mauricio Vieira Cabral e Araujo** — ORCID 0009-0007-6892-6570

## Implementacao da pagina institucional da Associacao MILK
- **Nuno Filipe Fernandes Vieira Cabral e Araujo** — ORCID 0009-0009-1781-4020

Registo conforme auditoria hiper multiaxial (24/09/2026). Revisao humana soberana do autor.
"""

def corrigir():
    if not CHAVE.exists(): print("ERRO: chave nao encontrada em", CHAVE); return 1
    t = token_instalacao()
    print("[OK] Token de instalacao obtido via App 5052910.")
    jobs = [("CITATION.cff", CITATION, "fix(autoria): autoria correta — Eduardo autor unico; Nuno creditado como implementador da pagina da associacao [gate multiaxial, ordem do autor]"),
            (".zenodo.json", ZENODO, "fix(metadata): ORCID de Eduardo corrigido (estava trocado com o de Nuno) [gate multiaxial]"),
            ("CONTRIBUTORS.md", CONTRIB, "docs: registo de contribuidores conforme auditoria semantica [gate multiaxial]")]
    falhas = 0
    for cam, conteudo, msg in jobs:
        sha = ficheiro(t, cam)
        corpo = {"message": msg, "content": base64.b64encode(conteudo.encode()).decode(), "branch": "master"}
        if sha: corpo["sha"] = sha
        c, j = gh("PUT", f"/repos/{REPO}/contents/{cam}", t, corpo)
        ok = c in (200, 201)
        falhas += 0 if ok else 1
        print(f"  [{'OK' if ok else 'FALHA ' + str(c)}] {cam}" + (f" — {j.get('message','')[:80]}" if not ok else ""))
    print("\nCONCLUIDO" if falhas == 0 else f"\n{falhas} falhas — cola-me a saida acima.")
    return 0 if falhas == 0 else 1

def testes():
    ok = True
    ok &= CHAVE.exists(); print(f"  [{'OK' if CHAVE.exists() else 'FALHA'}] chave pem no cofre")
    ok &= CHAVE.read_text(encoding="utf-8").startswith("-----BEGIN"); print(f"  [{'OK' if 'BEGIN' in CHAVE.read_text(encoding='utf-8')[:30] else 'FALHA'}] formato PEM valido")
    try: import jwt; import cryptography; print("  [OK] pyjwt+cryptography instaladas")
    except ImportError: print("  [FALTA] pip install pyjwt cryptography"); ok = False
    print("Resultado:", "OK" if ok else "INCOMPLETO"); return 0 if ok else 2

if __name__ == "__main__":
    raise SystemExit(corrigir() if (sys.argv[1:2] == ["corrigir"]) else testes())
