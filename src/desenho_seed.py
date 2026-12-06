# FICHEIRO: desenho_seed.py — guardar em C:\Users\Utilizador\MILK_AI_STATE_CANONICO\src (entrega 2026-09-21)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
desenho_seed.py — Ingestão do DESENHO MILK na IA (grafo neuronal relacional)

Planta no grafo, desde o primeiro arranque, o desenho completo do autor:
o não-método EPISTEME BODGER AND BADGER, os operadores com atribuição
honestas ([REF] = campo conceptual do autor referenciado; [ENG] = transposição
MILK), as geometrias Bimetria/Assimetria/Batimetria, a membrana NINCOMPOOP,
a camada pública CANOODLE, o gate unificado gate_milk G0-G10, as 8 camadas de
enriquecimento, as 5 camadas de leitura e modos de caminhar, os 13 estados de
decisão, a matriz de 3 caminhos, a cadeia de evidência E0-E3, os estados
epistémicos, o silêncio soberano, a frase matriz e o AGRADECIMENTO às pessoas
que assistiram à construção (como proveniência intelectual — nunca como
sujeitos de dados).

Domínio declarado: PATRIMÓNIO HISTÓRICO-CULTURAL / património imaterial
português (Convenção UNESCO 2003, Convenção de Faro 2005).

Regra de ouro: só acrescenta. Idempotente: correr duas vezes não duplica
(usar a mesma `fonte` canónica e os IDs estáveis do milk_neural).

Funciona em três modos, por ordem de preferência:
1. milk_neural.py presente → GrafoNeuronal real (nós + arestas + auditoria);
2. só milk_browser.py presente → via PonteNeural;
3. nenhum presente → escreve/merge direto em grafo_milk.json (formato legado).

Licença: EUPL-1.2
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

FONTE_SEED = "desenho_seed:milk_desenho_v1:2026-09-20"

# ---------------------------------------------------------------------------
# O DESENHO — conteúdo canónico
# ---------------------------------------------------------------------------

OBJETIVO_RAIZ = {
    "id": "desenho_raiz",
    "titulo": "MILK IA — desenho do autor",
    "texto": (
        "IA local para a preservação e mapeamento do património histórico-cultural "
        "e imaterial português. Associação MILK — 'Onde arte e afeto são casa e chão'. "
        "O desenho do autor e da sua pesquisa fazem parte da IA desde o primeiro "
        "arranque: não são documento passivo, são a fundação do grafo."
    ),
    "camada": "humana",
    "estado_epistemico": "anotacao_humana",
}

FRASE_MATRIZ = {
    "texto": "Abraçamos a escuta e a transformamos em infraestruturas.",
    "salvaguardas": (
        "Só com salvaguardas: escuta nunca sem consentimento; infraestrutura "
        "nunca sobre pessoas — arestas ligam SITUAÇÕES e NECESSIDADES, nunca pessoas."
    ),
}

NAO_METODO = {
    "nome": "EPISTEME BODGER AND BADGER",
    "natureza": "não-método MILK (engenharia do não-método)",
    "regras": [
        "BODGER may propose.",
        "BADGER may destroy.",
        "BADGER may fail to destroy.",
        "EPISTEME preserves the outcome with genealogy.",
    ],
    "principios": [
        "CRIAÇÃO != AUSÊNCIA DE CONTROLO",
        "RIGOR != DESTRUIÇÃO DA DIVERGÊNCIA",
        "A inteligência acontece na alternância.",
        "Evitar 'multi-agent theatre': dois agentes que simulam discordância "
        "partilhando contexto, premissa e incentivo.",
    ],
    "fluxo": ["BODGER/PROPOSTA", "BADGER/COUNTERPROOF", "CAUSAL_CHECK",
              "evidence/provenance/rights", "PROVISIONAL_RETENTION",
              "MANTER ALTERNATIVAS ↺"],
    "bodger_operacoes": ["associate_remote_nodes", "introduce_oblique_path",
                         "generate_possibility", "perform_collage",
                         "retain_anomaly", "open_unclassified_candidate",
                         "walk_rhizomatically", "create_hypothesis"],
    "badger_operacoes": ["request_provenance", "seek_counterevidence",
                         "run_bacon_operator", "run_thom_perturbation",
                         "check_causality", "check_rights",
                         "check_temporal_validity", "test_reidentification",
                         "challenge_ontology"],
}

# Operadores: [REF] campo conceptual do autor; [ENG] transposição MILK.
# Regra de atribuição honesta: nunca dizer que X "inventou" o motor MILK.
OPERADORES: List[Dict[str, str]] = [
    {"nome": "Francis Bacon", "papel": "operador de resistência à primeira narrativa",
     "ref": "tabelas de presença, ausência e graus na indução baconiana (Novum Organum)",
     "eng": "BACON_OPERATOR: contraexemplo permanece estruturalmente visível",
     "teste_nao_domesticacao": "10 evidências favoráveis + 1 contraexemplo forte → o contraexemplo fica visível"},
    {"nome": "Albert Camus", "papel": "operador contra a síntese forçada",
     "ref": "a revolta mantém a tensão sem reconciliação metafísica final",
     "eng": "A e B incompatíveis e robustos → guardar BOTH/tensão, nunca inventar síntese C",
     "teste_nao_domesticacao": "contradições coexistem genealogicamente"},
    {"nome": "René Thom", "papel": "operador de perturbação",
     "ref": "estabilidade estrutural, mudanças qualitativas, singularidades e catárofes",
     "eng": "THOM_PERTURBATION_ENGINE [ENG] — transposição MILK, não invenção de Thom",
     "teste_nao_domesticacao": "perturbar o consenso sem destruir a rede"},
    {"nome": "Werner Heisenberg", "papel": "limite hermenêutico explícito",
     "ref": "relações de indeterminação (1927) — quantidades canonicamente conjugadas",
     "eng": "uma incerteza não deve ser escondida (transposição declarada, não extensão científica)",
     "teste_nao_domesticacao": "declarar a incerteza, nunca generalizar 'toda observação altera o observado'"},
    {"nome": "wabi-sabi", "papel": "atenção ao não-acabado",
     "ref": "tradição estética japonesa — transposição culturalmente humilde e declaradamente parcial",
     "eng": "atenção à impermanência, austeridade, incompletude e formas não acabadas",
     "teste_nao_domesticacao": "não reduzir a tradição ao slogan 'beleza da imperfeição'"},
    {"nome": "glitch", "papel": "exposição de materialidades",
     "ref": "ruptura do funcionamento esperado; expõe limites e opacidades tecnológicas",
     "eng": "todo erro NÃO é automaticamente conhecimento",
     "teste_nao_domesticacao": "glitch é vestígio a examinar, não evidência por si"},
    {"nome": "Jacques Villeglé", "papel": "memória por décollage",
     "ref": "cartazes arrancados da rua, fragmentação, sobreposição, acaso composicional",
     "eng": "memória fragmentária em camadas, fontes e cortes recuperáveis",
     "teste_nao_domesticacao": "o resumo nunca se torna a única memória"},
    {"nome": "Maria Gabriela Llansol", "papel": "genealogia sem progressismo de versão",
     "ref": "escrita que desloca o regime de leitura; continuidade não cronológico-linear",
     "eng": "versão antiga que contradiz nova → ambas coexistem genealogicamente",
     "teste_nao_domesticacao": "a última versão nunca sobrescreve a primeira"},
    {"nome": "Edmund Husserl", "papel": "espessura temporal do presente",
     "ref": "retenção, presença, protensão e o inesperado",
     "eng": "SURPRISE_EVENT → REOPEN (evento inesperado reabre a leitura)",
     "teste_nao_domesticacao": "evento inesperado nunca é forçado na classe prevista"},
    {"nome": "Pierre Schaeffer", "papel": "suspensão da explicação imediata",
     "ref": "escuta reduzida / objeto sonoro",
     "eng": "SONDA MULTIESCUTA — sem fingir que todos os modos pertencem a Schaeffer",
     "teste_nao_domesticacao": "escutar antes de explicar"},
    {"nome": "Paul Klee e Wassily Kandinsky", "papel": "geometria como pensamento",
     "ref": "Pedagogical Sketchbook (Klee): linha, forma, superfície, movimento",
     "eng": "GRAMÁTICA VISUAL OPERACIONAL — a geometria deixa de ser decoração",
     "teste_nao_domesticacao": "a geometria serve a relação, não o ornamento"},
]

GEOMETRIAS = [
    {"nome": "Bimetria", "definicao": "não é média: conservação simultânea de dois regimes de medida"},
    {"nome": "Assimetria", "definicao": "conservação da diferença de posição/poder entre vozes e territórios"},
    {"nome": "Batimetria", "definicao": "medição da profundidade do que está submerso (léxico interno prévio à formalização)"},
]

NINCOMPOOP = {
    "nome": "NINCOMPOOP",
    "funcao": "membrana documental, jurídica e arquivística",
    "regra": ("NINCOMPOOP não deve governar como a MILK pensa. Deve governar o que "
              "ela pode tratar, conservar, afirmar, transformar e fazer circular."),
    "corpus": ["RGPD/EDPB", "Convenção de Faro (2005)", "UNESCO 2003 (património imaterial)",
               "MatrizPCI", "RPA", "IGAC", "NIS2", "BASE", "wp261"],
    "nota_consulta": ("Guidelines 02/2026 on Anonymisation (EDPB): em 2026-09-20 abertas a "
                      "consulta pública até 30/10/2026 → ingerir como DRAFT_PUBLIC_CONSULTATION, "
                      "jamais como guidance final consolidado."),
}

CANOODLE = {
    "nome": "CANOODLE",
    "funcao": "camada pública — dramaturgia 'O Mesmo Lugar Não Existe'",
    "principios": ["navegação por ressonância", "perder o tempo sem perder o lugar",
                   "atlas.associacaomilk.pt = real"],
}

GATE_MILK = {
    "nome": "gate_milk (unificado)",
    "natureza": "[PROPOSTA_ARQUITETONICA] — orquestra, não apaga identidades",
    "fontes_a_unificar": ["13 categorias milk_neural", "13 estados milk_browser",
                           "6 Auditores Preditivos da OblEquidade"],
    "gates": [
        "G0 — Integridade da fonte", "G1 — Classificação de acesso",
        "G2 — Dados pessoais/sensibilidade", "G3 — Direitos e licenças",
        "G4 — Segurança", "G5 — Epistemologia/evidência",
        "G6 — Semântica/anti-folclorização", "G7 — Interoperabilidade/schema",
        "G8 — Acessibilidade", "G9 — Publicabilidade", "G10 — Validação humana",
    ],
    "veredictos": ["PASS", "PASS_WITH_CONDITIONS", "HOLD", "BLOCK", "NOT_APPLICABLE"],
    "regra": "Nunca apenas um HTTP 403 indiferenciado.",
}

OITO_CAMADAS_ENRIQUECIMENTO = [
    "1. semântica/ontologia", "2. epistemologia", "3. proveniência E0-E3",
    "4. temporalidade", "5. causalidade", "6. jurídico/publicação",
    "7. memória/consolidação", "8. testes",
]

CINCO_CAMADAS_LEITURA = [
    ("humana", "intuitivo"), ("territorial", "sistemico"), ("documental", "lateral"),
    ("artistica", "rizomatico"), ("cientifica", "conversar"),
]

TREZE_ESTADOS = [
    "recebido", "triagem", "sensivel", "revisao_humana", "publicavel",
    "nao_publicavel", "precisa_consentimento", "precisa_anonimizacao",
    "encaminhar", "proposta_territorial", "dossie", "acao_artistica",
    "arquivar_sem_publicar",
]

TRES_CAMINHOS = [
    ("cuidado_imediato", "rede de apoio e encaminhamento humano — prioridade máxima"),
    ("resposta_territorial", "o lugar responde: junta, associação, artista, dispositivo MILK"),
    ("documentacao_financiamento", "vira dossiê, prova, candidatura, memória arquivada"),
]

ESTADOS_EPISTEMICOS = ["facto_fonte", "testemunho", "metadado", "anotacao_humana",
                       "inferencia_ia", "hipotese", "requisito_normativo", "proposicao_artistica"]

CADEIA_EVIDENCIA = {"E0": "origem", "E1": "extração", "E2": "transformação", "E3": "inferência"}

SILENCIO = {
    "regra": ("SILENCE ≠ consentimento ≠ recusa ≠ ausência ≠ desconhecido. "
              "Não se infere nada do silêncio; publicação vedada; revisão humana.")
}

# Referências teóricas do autor (crédito intelectual) — corrigido 2026-09-20:
# o autor esclareceu que "pessoas que assistiram" NÃO são as referências
# teóricas, são AS PESSOAS A QUEM VAI ASSISTIR com o instrumento. As
# comunidades assistidas só entram no grafo individualmente com consentimento
# e como SITUAÇÕES/NECESSIDADES (R-G3) — nunca como sujeitos de dados.
REFERENCIAS_TEORICAS = [
    {"nome": "Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)",
     "orcid": "0009-0007-6892-6570",
     "contribuicao": "autor do desenho, do não-método e da Semântica da OblEquidade; pesquisa, elaboração, testes, design e criação há mais de um ano"},
    {"nome": "Nuno", "orcid": "0009-0009-1781-4020",
     "contribuicao": "co-autor da Semântica da OblEquidade / Contrabando Cultural Positivo"},
    {"nome": "Paulo Freire", "contribuicao": "referência — escuta e pedagogia do oprimido"},
    {"nome": "Orlando Fals Borda", "contribuicao": "referência — investigação-ação participativa"},
    {"nome": "Bill Gaver", "contribuicao": "referência — design probes/cultural probes"},
    {"nome": "Rainer Maria Rilke", "contribuicao": "referência — perguntas vivas"},
    {"nome": "Ibn Arabi / Eckhart", "contribuicao": "referência — mística da escuta"},
    {"nome": "Data Feminism / Thick Data", "contribuicao": "referência — dados situados e encarnados"},
    {"nome": "Joffre Dumazedier", "contribuicao": "referência — Descanso+Divertimento+Desenvolvimento (fundamento do Campo do Possível)"},
    {"nome": "Maria da Graça Scliar-Cabral", "contribuicao": "referência — método global de leitura (LOTE023/039/L024)"},
    {"nome": "Luis Buñuel / psicanálise (Lacan/Cesariny)", "contribuicao": "eixo surrealista — por destilar"},
    {"nome": "SAMHSA/OARS", "contribuicao": "referência — entrevista motivacional ao serviço da escuta"},
]

DOMINIO_PATRIMONIO = {
    "nome": "Património histórico-cultural e imaterial português",
    "instrumentos": ["UNESCO 2003", "Convenção de Faro 2005", "Inventário PCI",
                     "CAOP2024/2025 (DGT)", "Leitura territorial — Título VIII Art.56-66"],
    "regra_anti_folclorizacao": ("G6: o património não é pitoresco; é vivo, situado e "
                                 "detido por comunidades. A IA documenta, não expropria."),
}

# AS PESSOAS A QUEM O AUTOR VAI ASSISTIR com o instrumento (correção 2026-09-20):
# não são dados — são a razão de ser da IA. Só entram no grafo como situações e
# necessidades, individualmente, com consentimento e revisão humana (R-G3).
PESSOAS_A_ASSISTIR = {
    "declaracao": (
        "As pessoas a quem o autor vai assistir com este instrumento são a razão de "
        "ser da MILK IA. A pesquisa, elaboração, testes, design e criação do "
        "instrumento foram feitos pelo autor durante mais de um ano para elas. "
        "Cada pessoa assistida entra no grafo apenas como SITUAÇÃO e NECESSIDADE, "
        "nunca como sujeito de dados: consentimento explícito, cofre suíço, "
        "revisão humana soberana, silêncio respeitado. Assistir nunca é vigiar."
    ),
    "principios": [
        "IA assistiva, nunca decisória (R-G1)",
        "arestas ligam SITUAÇÕES/NECESSIDADES, nunca pessoas (R-G3)",
        "consentimento antes de tudo; SILENCE ≠ consentimento",
        "o cuidado imediato é o caminho de prioridade máxima",
        "a comunidade detém o seu património; a IA documenta, não expropria",
    ],
}


# ---------------------------------------------------------------------------
# Motor de ingestão (3 modos)
# ---------------------------------------------------------------------------

class IngestorDesenho:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.modo = "json"
        self.grafo_api = None
        try:
            import milk_neural as mn
            self.grafo_api = mn.GrafoNeuronal(self.root)
            self.modo = "milk_neural"
        except Exception:
            try:
                import milk_browser as mb
                if getattr(mb, "_MILK_NEURAL_OK", False):
                    self.grafo_api = mb._mn.GrafoNeuronal(self.root)
                    self.modo = "milk_neural"
                else:
                    self.modo = "json"
            except Exception:
                self.modo = "json"
        self.grafo_file = self.root / "grafo_milk.json"
        self._json = self._ler_json()

    def _ler_json(self) -> Dict[str, Any]:
        if self.grafo_file.exists():
            try:
                g = json.loads(self.grafo_file.read_text(encoding="utf-8"))
            except Exception:
                g = {}
        else:
            g = {}
        g.setdefault("nos", [])
        g.setdefault("arestas", [])
        g.setdefault("meta", {})
        return g

    # --- interface unificada: adicionar nó ---
    def no(self, id_no: str, texto: str, tipo: str = "conceito",
           camada: str = "territorial", estado_epistemico: str = "anotacao_humana",
           extra: Dict[str, Any] | None = None) -> str:
        extra = extra or {}
        if self.modo == "milk_neural":
            pac = self.grafo_api.adicionar_no(
                texto, camada=camada, fonte=FONTE_SEED, node_type=tipo,
                estado_epistemico=estado_epistemico,
                **{k: v for k, v in extra.items()
                   if k in ("territorio", "freguesia", "municipio", "confianca")})
            no_id = pac["publico"]["id"]
        else:
            no_id = id_no
            if not any(n.get("id") == no_id for n in self._json["nos"]):
                self._json["nos"].append({
                    "id": no_id, "tipo": tipo, "texto": texto, "camada": camada,
                    "estado_epistemico": estado_epistemico, "origem": "desenho_seed",
                    "fonte": FONTE_SEED, "data": datetime.now(timezone.utc).isoformat(),
                    **extra,
                })
        return no_id

    # --- interface unificada: ligar ---
    def aresta(self, origem: str, destino: str, tipo: str = "constitui",
               estado_epistemico: str = "anotacao_humana", notas: str = "") -> None:
        if self.modo == "milk_neural":
            try:
                self.grafo_api.ligar_nos(origem, destino, tipo_relacao=tipo,
                                         camada="territorial",
                                         estado_epistemico=estado_epistemico,
                                         validacao_humana="aprovada",
                                         notas=notas)
            except Exception:
                pass
        else:
            chave = f"{origem}|{tipo}|{destino}"
            if not any(a.get("chave") == chave for a in self._json["arestas"]):
                self._json["arestas"].append({
                    "chave": chave, "origem": origem, "destino": destino,
                    "tipo": tipo, "estado_epistemico": estado_epistemico,
                    "notas": notas, "origem_fonte": FONTE_SEED,
                })

    def guardar(self) -> Dict[str, Any]:
        if self.modo == "milk_neural":
            self.grafo_api._guardar()
            try:
                st = self.grafo_api.status()
            except Exception:
                st = {}
            return {"modo": "milk_neural", "status": st}
        self.grafo_file.write_text(
            json.dumps(self._json, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"modo": "json", "nos": len(self._json["nos"]),
                "arestas": len(self._json["arestas"])}


# ---------------------------------------------------------------------------
# A INGESTÃO DO DESENHO
# ---------------------------------------------------------------------------

def ingest(root: Path) -> Dict[str, Any]:
    ing = IngestorDesenho(root)

    raiz = ing.no("desenho_raiz", OBJETIVO_RAIZ["texto"], tipo="desenho",
                  camada="humana", estado_epistemico="anotacao_humana")

    dominio = ing.no("dominio_patrimonio", json.dumps(DOMINIO_PATRIMONIO, ensure_ascii=False),
                     tipo="dominio", estado_epistemico="requisito_normativo")
    ing.aresta(raiz, dominio, "define_dominio")

    frase = ing.no("frase_matriz",
                   FRASE_MATRIZ["texto"] + " — " + FRASE_MATRIZ["salvaguardas"],
                   tipo="frase_matriz", camada="humana", estado_epistemico="anotacao_humana")
    ing.aresta(raiz, frase, "orienta")

    # EPISTEME
    ep = ing.no("episteme", NAO_METODO["nome"] + " — " + NAO_METODO["natureza"],
                tipo="nao_metodo", camada="documental")
    for regra in NAO_METODO["regras"] + NAO_METODO["principios"]:
        ing.aresta(ep, ing.no("regra_" + regra[:24].replace(" ", "_").replace("!", ""),
                              regra, tipo="regra", estado_epistemico="anotacao_humana"),
                   "regra_de")
    ing.aresta(raiz, ep, "constitui")

    # Operadores (com atribuição honesta REF/ENG)
    for op in OPERADORES:
        id_op = "op_" + op["nome"].replace(" ", "_").replace(".", "").replace("é", "e")[:30]
        no_op = ing.no(id_op,
                       f"[REF] {op['nome']}: {op['ref']} | [ENG] transposição MILK: {op['eng']}",
                       tipo="operador", camada="documental", estado_epistemico="metadado")
        ing.aresta(ep, no_op, "operador_de", notas="atribuição honesta REF/ENG")
        ing.aresta(no_op, ing.no(id_op + "_teste", op["teste_nao_domesticacao"],
                                 tipo="teste_nao_domesticacao"), "testado_por")

    # Geometrias
    for g in GEOMETRIAS:
        ng = ing.no("geo_" + g["nome"].lower(), g["nome"] + ": " + g["definicao"],
                    tipo="geometria", camada="cientifica", estado_epistemico="proposicao_artistica")
        ing.aresta(ep, ng, "mede_com")

    # NINCOMPOOP + CANOODLE
    nin = ing.no("nincompoop", json.dumps(NINCOMPOOP, ensure_ascii=False),
                 tipo="membrana_juridica", estado_epistemico="requisito_normativo")
    ing.aresta(raiz, nin, "limita")
    can = ing.no("canoodle", json.dumps(CANOODLE, ensure_ascii=False),
                 tipo="camada_publica", camada="artistica")
    ing.aresta(raiz, can, "expoe")

    # gate_milk G0-G10
    gate = ing.no("gate_milk", json.dumps(GATE_MILK, ensure_ascii=False),
                  tipo="gate", estado_epistemico="requisito_normativo")
    ing.aresta(raiz, gate, "governa")
    for g in GATE_MILK["gates"]:
        ing.aresta(gate, ing.no("gate_" + g.split(" ")[0], g, tipo="criterio_gate",
                                estado_epistemico="requisito_normativo"), "criterio_de")

    # 8 camadas de enriquecimento
    for c in OITO_CAMADAS_ENRIQUECIMENTO:
        ing.aresta(raiz, ing.no("cam_enr_" + c.split(".")[0].strip(), c,
                                tipo="camada_enriquecimento"), "enriquece")

    # 5 camadas de leitura ↔ modos de caminhar
    for camada, modo in CINCO_CAMADAS_LEITURA:
        n = ing.no("leitura_" + camada, f"camada {camada} → modo {modo}",
                   tipo="camada_leitura", camada=camada)
        ing.aresta(raiz, n, "le_por")

    # 13 estados de decisão
    for est in TREZE_ESTADOS:
        ing.aresta(raiz, ing.no("estado_" + est, est, tipo="estado_decisao"), "decide_com")

    # 3 caminhos
    for cam, desc in TRES_CAMINHOS:
        ing.aresta(raiz, ing.no("caminho_" + cam, f"{cam}: {desc}",
                                tipo="caminho"), "responde_por")

    # Estados epistémicos + E0-E3 + silêncio
    epist = ing.no("estados_epistemicos", " | ".join(ESTADOS_EPISTEMICOS),
                   tipo="regime_epistemico", estado_epistemico="metadado")
    ing.aresta(ep, epist, "classifica_com")
    evid = ing.no("cadeia_evidencia", json.dumps(CADEIA_EVIDENCIA, ensure_ascii=False),
                  tipo="cadeia_evidencia")
    ing.aresta(raiz, evid, "prova_por")
    sil = ing.no("silencio_soberano", SILENCIO["regra"], tipo="regra_silencio",
                 camada="humana", estado_epistemico="requisito_normativo")
    ing.aresta(raiz, sil, "preserva")

    # Referências teóricas (crédito intelectual — nunca sujeitos de dados)
    ag = ing.no("referencias_teoricas",
                "Referências teóricas e pessoas que sustentam o desenho. "
                "Crédito intelectual — nunca sujeitos de dados (R-G3).",
                tipo="referencia", camada="humana", estado_epistemico="anotacao_humana")
    ing.aresta(raiz, ag, "fundamenta")
    for p in REFERENCIAS_TEORICAS:
        texto = f"{p['nome']} — {p['contribuicao']}" + \
                (f" (ORCID {p['orcid']})" if p.get("orcid") else "")
        ing.aresta(ag, ing.no("ref_" + p["nome"].split("(")[0].strip().replace(" ", "_")[:30],
                              texto, tipo="referencia_pessoa", camada="humana",
                              estado_epistemico="metadado"), "fundamenta")

    # AS PESSOAS A QUEM O AUTOR VAI ASSISTIR — a razão de ser da IA
    pa = ing.no("pessoas_a_assistir",
                PESSOAS_A_ASSISTIR["declaracao"],
                tipo="razao_de_ser", camada="humana", estado_epistemico="anotacao_humana")
    ing.aresta(raiz, pa, "existe_para")
    for pr in PESSOAS_A_ASSISTIR["principios"]:
        ing.aresta(pa, ing.no("assistir_" + pr[:24].replace(" ", "_").replace(";", ""),
                              pr, tipo="principio_assistencia",
                              estado_epistemico="requisito_normativo"), "compromisso")

    # Biblioteca do autor — dissertação de mestrado (ver biblioteca_seed.py)
    bib = ing.no("biblioteca_do_autor",
                 "Biblioteca pessoal e de pesquisa do autor, incl. a dissertação de "
                 "mestrado 'A dialogia lúdica do professor de cursinho pré-vestibular: "
                 "que diálogo é este?' (UMESP, 2009). ingerida por biblioteca_seed.py.",
                 tipo="biblioteca", camada="documental", estado_epistemico="metadado")
    ing.aresta(raiz, bib, "alimenta")

    return ing.guardar()


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    resultado = ingest(root)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    print("Desenho ingerido. A MILK IA nasce a conhecer o desenho do autor.")


if __name__ == "__main__":
    main()