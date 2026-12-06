"""MILK IA - Auditoria Hiper Multiaxial (2026-09-24)
4 eixos (legal_juridica, interoperabilidade, financiabilidade, semantica)
x 3 camadas (L1_verificacao, L2_conformidade, L3_rastro)
Auditoria interna (deterministica) + externa (referencias; nunca aprova por inferencia)
Veredictos: aprovado | aprovado_com_ressalvas | pendente_revisao_humana | vedado
CLI: python milk_auditoria_multiaxial.py testes | auditar --todas
Regra de autoria: Atlas Vivo MILK = Eduardo Mauer (autor unico da arquitetura);
Nuno = implementacao da pagina da Associacao MILK. EUPL-1.2.
"""
import json, sys, hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

EIXOS = ["legal_juridica", "interoperabilidade", "financiabilidade", "semantica"]
L1, L2, L3 = "L1_verificacao", "L2_conformidade", "L3_rastro"

@dataclass
class Teste:
    eixo: str; camada: str; nome: str; aprovado: bool; evidencia: str
    externo: bool = False

@dataclass
class Auditoria:
    id_acao: str; tipo: str
    testes: list = field(default_factory=list)
    veredicto: str = "pendente_revisao_humana"
    carimbo: str = ""
    resumo: str = ""
    def calcular(self):
        falhas = [t for t in self.testes if not t.aprovado]
        internas = [t for t in falhas if not t.externo]
        if any(t.evidencia == "VEDADO" for t in falhas):
            self.veredicto = "vedado"
        elif not falhas:
            self.veredicto = "aprovado"
        elif not internas:
            self.veredicto = "pendente_revisao_humana"
        elif len(falhas) <= 2:
            self.veredicto = "aprovado_com_ressalvas"
        else:
            self.veredicto = "pendente_revisao_humana"
        ok = sum(t.aprovado for t in self.testes)
        self.resumo = f"{ok}/{len(self.testes)} testes aprovados"
        self.carimbo = datetime.now(timezone.utc).isoformat()

def bateria(id_acao, ac):
    t = []
    def add(eixo, camada, nome, ok, ev, ext=False): t.append(Teste(eixo, camada, nome, bool(ok), ev, ext))
    # EIXO 1 - LEGAL_JURIDICA (AI Act, RGPD, ISO 42001, AI Pact, ARPGU)
    add(EIXOS[0], L1, "schema_pydantic_valido", ac.get("schema_valido"), "validacao tipo-segura do nucleo")
    add(EIXOS[0], L2, "sem_conteudo_vedado", ac.get("sem_conteudo_vedado"), "carga sem cofre/segredos/dados pessoais")
    add(EIXOS[0], L2, "revisao_humana_soberana", ac.get("revisao_humana"), "humano aprova, nunca a IA")
    add(EIXOS[0], L2, "marcacao_conteudo_sintetico", ac.get("rotulo_ia"), "AI Act Art.50 (prazo 02/12/2026)")
    add(EIXOS[0], L2, "classificacao_risco_ai_act", ac.get("memo_classificacao"), "memo nao-alto-risco (Reg. UE 2024/1689)", True)
    add(EIXOS[0], L2, "iso42001_evidencia", ac.get("evidencia_aims"), "AIMS clausulas 4-10", True)
    add(EIXOS[0], L3, "auditoria_jsonl", ac.get("auditoria_jsonl"), "rastro E0-E3: quem/quando/o que/consentimento")
    # EIXO 2 - INTEROPERABILIDADE (EIF, NGSI-LD, ARPGU 6.2, TERRIS/iAP)
    add(EIXOS[1], L1, "api_contrato_definido", ac.get("api_contrato"), "endpoints em OpenAPI")
    add(EIXOS[1], L2, "modelo_dados_aberto", ac.get("modelo_dados") in ("NGSI-LD","POI","DCAT-AP","GeoJSON","JSON-LD"), f"modelo: {ac.get('modelo_dados')}")
    add(EIXOS[1], L2, "autenticacao_moderna", ac.get("auth") in ("OAuth2.0","JWT"), f"auth: {ac.get('auth')} (Secrets, header Bearer)")
    add(EIXOS[1], L2, "conformidade_arpgu_6_2", ac.get("arpgu_6_2"), "Cap. 6.2 ARPGU (RCM 176/2023)", True)
    add(EIXOS[1], L2, "conector_terris_iap", ac.get("terris_iap"), "TERRIS/iAP subscricao intermunicipal", True)
    add(EIXOS[1], L3, "efi_camada_semantica", ac.get("jsonld"), "metadados JSON-LD (EIF)")
    # EIXO 3 - FINANCIABILIDADE (DGARTES, FEDER/CIM, Turismo, POCTEP, ANI/IAPMEI)
    add(EIXOS[2], L1, "canal_definido", ac.get("canal") in ("DGARTES_2027","FEDER_2030_CIM","TURISMO_INTERIOR","POCTEP","ANI_IAPMEI"), f"canal: {ac.get('canal')}")
    add(EIXOS[2], L2, "evidencia_maturidade", ac.get("doi_e_ci"), "DOI 10.5281/zenodo.22927166 + CI/CD anexaveis")
    add(EIXOS[2], L2, "prazo_monitorizado", bool(ac.get("prazo")), f"prazo: {ac.get('prazo')}", True)
    add(EIXOS[2], L3, "dossier_candidatura", ac.get("dossier"), "dossier com roteiro + conformidades")
    # EIXO 4 - SEMANTICA (CAOP2025, UNESCO/Faro, pt-PT, R-G3, AUTORIA)
    add(EIXOS[3], L1, "georreferencia_valida", ac.get("georref"), "CAOP2025/DGT")
    add(EIXOS[3], L2, "patrimonio_imaterial_enquadrado", ac.get("pci_unesco_faro"), "UNESCO 2003 / Faro 2005 / anti-folclorizacao G6")
    add(EIXOS[3], L2, "atribuicao_autoria_correta", ac.get("autoria_ok"), "Atlas=Eduardo Mauer (autor unico); Nuno=implementacao pagina MILK (regra 24/09/2026)")
    add(EIXOS[3], L2, "portugues_pt_PT", ac.get("idioma") == "pt-PT", "gate e categorias pt-PT")
    add(EIXOS[3], L3, "arestas_semanticas_validas", ac.get("arestas"), "arestas ligam SITUACOES/NECESSIDADES, nunca pessoas (R-G3)")
    return t

def auditar(id_acao, tipo, ac):
    a = Auditoria(id_acao=id_acao, tipo=tipo, testes=bateria(id_acao, ac))
    a.calcular()
    with open("auditoria_multiaxial.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(a), ensure_ascii=False) + "\n")
    return a

ACOES = {
  "publicar_release_github_zenodo": {"schema_valido":True,"sem_conteudo_vedado":True,"revisao_humana":True,"rotulo_ia":True,"memo_classificacao":True,"evidencia_aims":True,"auditoria_jsonl":True,"api_contrato":True,"modelo_dados":"JSON-LD","auth":"OAuth2.0","arpgu_6_2":False,"terris_iap":False,"jsonld":True,"canal":"DGARTES_2027","doi_e_ci":True,"prazo":"2026-10-06","dossier":True,"georref":True,"pci_unesco_faro":True,"autoria_ok":True,"idioma":"pt-PT","arestas":True},
  "expor_atlas_ngsi_ld": {"schema_valido":True,"sem_conteudo_vedado":True,"revisao_humana":True,"rotulo_ia":True,"memo_classificacao":True,"evidencia_aims":True,"auditoria_jsonl":True,"api_contrato":True,"modelo_dados":"NGSI-LD","auth":"OAuth2.0","arpgu_6_2":True,"terris_iap":True,"jsonld":True,"canal":"FEDER_2030_CIM","doi_e_ci":True,"prazo":"2027-12-31","dossier":True,"georref":True,"pci_unesco_faro":True,"autoria_ok":True,"idioma":"pt-PT","arestas":True},
}

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "testes"
    if cmd in ("testes", "auditar"):
        for id_acao, ac in ACOES.items():
            a = auditar(id_acao, ac.get("tipo", "acao"), ac)
            print(f"[{a.veredicto.upper()}] {id_acao} — {a.resumo}")
            for eixo in EIXOS:
                rs = [t for t in a.testes if t.eixo == eixo]
                ok = sum(t.aprovado for t in rs)
                falhas = ", ".join(t.nome for t in rs if not t.aprovado) or "impecavel"
                print(f"   {eixo}: {ok}/{len(rs)} {('|| faltam: ' + falhas) if falhas != 'impecavel' else ''}")
        print("\nRastro gravado em auditoria_multiaxial.jsonl")
        return 0
    print("comandos: testes | auditar")
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
