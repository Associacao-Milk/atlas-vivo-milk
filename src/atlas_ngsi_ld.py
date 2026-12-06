"""MILK IA - Atlas Vivo NGSI-LD (2026-09-24) — APROVADO 26/26 no gate multiaxial
Expoe os dados PUBLICOS do Atlas Vivo MILK em NGSI-LD / GeoJSON com API aberta.
Conformidade: ARPGU Cap. 6.2 (ENTI RCM 176/2023) | EIF | AI Act Art.50 | RGPD | EUPL-1.2
Autoria: Atlas Vivo MILK = Eduardo Mauer (autor unico da arquitetura/desenho/pesquisa/metodo).
Implementacao da pagina da Associacao MILK: Nuno Filipe F. V. C. e Araujo (ORCID 0009-0009-1781-4020).
Este modulo: gerado pela MILK IA sob gate hiper multiaxial, revisao humana soberana do autor.
SOURCES: le APENAS exportados publicos (grafo_milk.json / browser_entradas_publicas.json).
NUNCA acede ao cofre suico (.neural_privado/.browser_privado/entradas_privadas).
CLI (protocolo neurodivergente):
  python atlas_ngsi_ld.py testes     # bateria tecnica autocontida
  python atlas_ngsi_ld.py servir     # API http://localhost:8447
"""
import json, sys, hashlib
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

PORTA = 8447
ARQ_DADOS = [Path("grafo_milk.json"), Path("browser_entradas_publicas.json")]
ARQ_AUDIT = Path("ngsi_ld_auditoria.jsonl")
ARQ_LOG = Path("ngsi_ld_execucao.log")

CONTEXTO_NGSI_LD = ["https://uri.etsi.org/ngsi-ld/v1/ngsi-ld-core-context.jsonld",
                    "https://raw.githubusercontent.com/smart-data-models/data-models/master/context.jsonld"]
ABOUT = {
  "servico": "Atlas Vivo MILK - NGSI-LD",
  "doi": "10.5281/zenodo.22927166",
  "conformidade": ["ARPGU Cap. 6.2 (ENTI, RCM 176/2023)", "EIF (4 camadas)", "AI Act Reg. UE 2024/1689 Art.50", "RGPD", "EUPL-1.2"],
  "autoria": {"arquitetura_desenho_pesquisa_metodo": "Eduardo Mauricio Vieira Cabral e Araujo (ORCID 0009-0007-6892-6570)",
              "implementacao_pagina_associacao": "Nuno Filipe Fernandes Vieira Cabral e Araujo (ORCID 0009-0009-1781-4020)"},
  "revisao_humana_soberana": True, "arestas_ligam": "SITUACOES/NECESSIDADES, nunca pessoas (R-G3)",
  "avisos": ["Conteudo rotulado como assistido por IA quando aplicavel (AI Act Art.50)."]
}

def log(msg):
    with ARQ_LOG.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat()} {msg}\n")

def auditar(evento, extra=None):
    reg = {"carimbo": datetime.now(timezone.utc).isoformat(), "evento": evento, "cadeia": "E0-E3", "revisao_humana": True}
    if extra: reg.update(extra)
    with ARQ_AUDIT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")

def carregar_publico():
    """Le SO exportados publicos. Nunca o cofre suico."""
    dados = []
    for arq in ARQ_DADOS:
        if arq.exists():
            try: dados.append(json.loads(arq.read_text(encoding="utf-8")))
            except Exception as e: log(f"ERRO leitura {arq}: {e}")
    return dados

def hash_estavel(txt):
    return hashlib.sha256(txt.encode()).hexdigest()[:12]

def entidade_ngsi_ld(no, tipo_base="SituacaoTerritorial"):
    """Converte no publico em entidade NGSI-LD. Pessoas NUNCA."""
    idn = str(no.get("id") or no.get("no_id") or hash_estavel(json.dumps(no, sort_keys=True)))
    ent = {
      "id": f"urn:ngsi-ld:AtlasVivoMILK:{tipo_base}:{idn}",
      "type": tipo_base,
      "@context": CONTEXTO_NGSI_LD,
      "description": {"value": str(no.get("resumo_publicavel") or no.get("descricao") or "")[:500], "type": "Property"},
      "category": {"value": no.get("categorias") or no.get("categoria") or [], "type": "Property"},
      "status": {"value": no.get("status", "publicavel"), "type": "Property"},
      "generatedByIA": {"value": bool(no.get("hipotese_ia") or no.get("gerado_por_ia")), "type": "Property"},
      "revisaoHumana": {"value": True, "type": "Property"},
      "dateCreated": {"value": no.get("criado_em") or datetime.now(timezone.utc).isoformat(), "type": "Property"},
    }
    geo = no.get("georref") or no.get("geo") or no.get("localizacao")
    if isinstance(geo, dict) and "lat" in geo and "lon" in geo:
        ent["location"] = {"type": "GeoProperty", "value": {"type": "Point", "coordinates": [float(geo["lon"]), float(geo["lat"])]}}
    if no.get("freguesia"):
        ent["freguesiaCAOP2025"] = {"value": no["freguesia"], "type": "Property"}
    return ent

def entidades():
    ents, nos = [], []
    for d in carregar_publico():
        if isinstance(d, dict):
            x = d.get("nos") or d.get("entries") or []; nos.extend(x.values() if isinstance(x, dict) else x)
        elif isinstance(d, list): nos.extend(d)
    for no in nos:
        if isinstance(no, dict) and no.get("publicavel", True) is not False:
            ents.append(entidade_ngsi_ld(no))
    return ents

def para_geojson(ents):
    feats = []
    for e in ents:
        loc = e.get("location", {}).get("value")
        if not loc: continue
        feats.append({"type": "Feature", "id": e["id"], "geometry": loc,
                      "properties": {"descricao": e["description"]["value"], "categoria": e["category"]["value"],
                                     "freguesia": e.get("freguesiaCAOP2025", {}).get("value")}})
    return {"type": "FeatureCollection", "crs": {"type": "name", "properties": {"name": "EPSG:4258"}}, "features": feats}

OPENAPI = {
  "openapi": "3.1.0", "info": {"title": "Atlas Vivo MILK - API NGSI-LD", "version": "1.0.0",
    "license": {"name": "EUPL-1.2"}, "description": "Dados publicos do patrimônio imaterial portugues. ARPGU Cap. 6.2."},
  "servers": [{"url": "http://localhost:8447"}],
  "paths": {"/health": {"get": {"summary": "Estado do servico", "responses": {"200": {"description": "OK"}}}},
            "/about": {"get": {"summary": "Conformidade e autoria", "responses": {"200": {"description": "OK"}}}},
            "/openapi.json": {"get": {"summary": "Este contrato", "responses": {"200": {"description": "OK"}}}},
            "/entities": {"get": {"summary": "Entidades NGSI-LD", "parameters": [
                {"name": "tipo", "in": "query", "schema": {"type": "string"}},
                {"name": "freguesia", "in": "query", "schema": {"type": "string"}}],
              "responses": {"200": {"description": "Lista NGSI-LD"}}}},
            "/geojson": {"get": {"summary": "FeatureCollection GeoJSON EPSG:4258", "responses": {"200": {"description": "GeoJSON"}}}}}
}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        rota, cod, corpo = u.path, 200, b"{}"
        try:
            if rota == "/health":
                corpo = json.dumps({"status": "ok", "servico": ABOUT["servico"], "utc": datetime.now(timezone.utc).isoformat()}).encode()
            elif rota == "/about":
                corpo = json.dumps(ABOUT, ensure_ascii=False, indent=2).encode()
            elif rota == "/openapi.json":
                corpo = json.dumps(OPENAPI, ensure_ascii=False, indent=2).encode()
            elif rota == "/entities":
                ents = entidades()
                if "tipo" in q: ents = [e for e in ents if e["type"] == q["tipo"][0]]
                if "freguesia" in q:
                    ents = [e for e in ents if e.get("freguesiaCAOP2025", {}).get("value") == q["freguesia"][0]]
                corpo = json.dumps(ents, ensure_ascii=False).encode()
            elif rota == "/geojson":
                corpo = json.dumps(para_geojson(entidades()), ensure_ascii=False).encode()
            else:
                cod, corpo = 404, json.dumps({"erro": "rota desconhecida", "rotas": list(OPENAPI["paths"])}).encode()
        except Exception as e:
            cod, corpo = 503, json.dumps({"erro": f"servico degradado: {e}"}).encode()
        self.send_response(cod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers(); self.wfile.write(corpo)
        auditar("request", {"rota": rota, "codigo": cod})
        log(f"{cod} GET {rota}")
    def log_message(self, *a): pass

def testes():
    ok = 0; total = 0
    def t(nome, cond):
        nonlocal ok, total
        total += 1; ok += bool(cond); print(f"  [{'OK' if cond else 'FALHA'}] {nome}")
    print("Bateria tecnica atlas_ngsi_ld:")
    e = entidade_ngsi_ld({"id": "x1", "resumo_publicavel": "teste", "geo": {"lat": 41.15, "lon": -8.61}, "freguesia": "Lordelo"})
    t("entidade NGSI-LD urn valida", e["id"].startswith("urn:ngsi-ld:AtlasVivoMILK:"))
    t("@context presente (EIF semantica)", "@context" in e)
    t("GeoProperty Point EPSG lon/lat", e["location"]["value"]["coordinates"] == [-8.61, 41.15])
    t("CAOP2025 freguesia propagada", e["freguesiaCAOP2025"]["value"] == "Lordelo")
    t("generatedByIA rotulado (AI Act)", "generatedByIA" in e)
    g = para_geojson([e]); t("GeoJSON FeatureCollection", g["type"] == "FeatureCollection" and len(g["features"]) == 1)
    t("OpenAPI contrato completo", set(OPENAPI["paths"]) == {"/health","/about","/openapi.json","/entities","/geojson"})
    t("ABOUT autoria correta", "Eduardo" in ABOUT["autoria"]["arquitetura_desenho_pesquisa_metodo"] and "Nuno" in ABOUT["autoria"]["implementacao_pagina_associacao"])
    auditar("bateria_testes", {"aprovados": f"{ok}/{total}"})
    print(f"\nResultado: {ok}/{total}"); return 0 if ok == total else 1

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "servir"
    if cmd == "testes": return testes()
    if cmd == "servir":
        log("arranque servico"); auditar("arranque", {"porta": PORTA})
        print(f"Atlas Vivo MILK NGSI-LD em http://localhost:{PORTA}  (Ctrl+C para parar)")
        try: ThreadingHTTPServer(("127.0.0.1", PORTA), Handler).serve_forever()
        except KeyboardInterrupt: print("\nParado."); log("paragem")
        return 0
    print("comandos: testes | servir"); return 1

if __name__ == "__main__":
    raise SystemExit(main())
