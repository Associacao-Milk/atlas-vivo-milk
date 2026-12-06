# -*- coding: utf-8 -*-
"""
milk_browser.py — Browser de Leitura Governada MILK/Atlas v1 (2026-09-19)
Módulo da arquitetura neuronal relacional da MILK IA (par do milk_neural.py).

Implementa a especificação "BROWSER DE LEITURA GOVERNADA MILK/ATLAS — v1 —
2026-04-28" (Associação MILK), preservada no corpus como
BROWSER_DE_LEITURA_GOVERNADA_MILK_ATLAS.md.

Princípios (herdados do documento):
  - Ler SITUAÇÕES, nunca classificar pessoas. O output não é "esta pessoa é X";
    é "há uma situação que pode exigir mediação, cuidado, encaminhamento".
  - IA assistiva, nunca decisória: toda entrada sensível vai a revisão humana.
  - Separação cofre suíço: campos públicos num ficheiro; texto bruto, contacto,
    consentimento e categorias sensíveis noutro (privado, fora de qualquer
    índice público e do GitHub).
  - Matriz de 3 caminhos por necessidade: cuidado imediato / resposta
    territorial / documentação-financiamento.
  - Auditoria registada de cada decisão.

Python puro (stdlib). Sem dependências. Opcional: Ollama local (porta 11434)
para geração de hipóteses — se indisponível, funciona só com heurísticas.

Uso:
  python milk_browser.py ingest --texto "ficheiro.txt" --freguesia X --municipio Y
  python milk_browser.py ingest --stdin
  python milk_browser.py listar [--estado revisao_humana]
  python milk_browser.py revisar ID --decisao publicar|bloquear|anonimizar|encaminhar
  python milk_browser.py caminhos ID
  python milk_browser.py hipotese ID        (usa Ollama se disponível)
  python milk_browser.py grafo              (sincroniza arestas com grafo_milk.json)
  python milk_browser.py auditoria [--id ID]
  python milk_browser.py exportar_publico   (gera saida_publica.json — só campos públicos)

Licença do código público: EUPL-1.2 (recomendação do documento-matriz).
"""

import argparse
import datetime as _dt
import json
import os
import re
import sys
import uuid

# ----------------------------------------------------------------------------
# Ficheiros (ao lado do milk_neural.py, mesma pasta do estado canónico)
# ----------------------------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
F_PUBLICO = os.path.join(BASE, "browser_entradas_publicas.json")
F_PRIVADO = os.path.join(BASE, ".browser_privado", "entradas_privadas.json")  # ponto = fora do GitHub/índice
F_AUDITORIA = os.path.join(BASE, "browser_auditoria.jsonl")
F_GRAFO = os.path.join(BASE, "grafo_milk.json")
F_MEM_RELA = os.path.join(BASE, "memoria_relacional.json")

# ----------------------------------------------------------------------------
# Os 13 estados de decisão (secção 9 do documento-matriz)
# ----------------------------------------------------------------------------
ESTADOS = [
    "recebido", "triagem", "sensivel", "revisao_humana",
    "publicavel", "nao_publicavel", "precisa_consentimento",
    "precisa_anonimizacao", "encaminhar", "proposta_territorial",
    "dossie", "acao_artistica", "arquivar_sem_publicar",
]

# ----------------------------------------------------------------------------
# Núcleo de risco e salvaguarda (secção 5) — gate ANTES de qualquer publicação.
# Palavras-gatilho em pt-PT, deliberadamente amplas: o gate falha para o lado
# da revisão humana, nunca para o lado da exposição.
# ----------------------------------------------------------------------------
CATEGORIAS_SENSIVEIS = {
    "menores": [r"\bmenor(es)?\b", r"\bcrian[çc]a(s)?\b", r"\bfilh[oa]s?\b", r"\bescola\b.*\bano\b"],
    "saude": [r"\bsa[úu]de\b", r"\bdoente\b", r"\bdiagn[óo]stico\b", r"\bmedica[çc][ãa]o\b", r"\bhospital\b", r"\bum tratamento\b"],
    "religiao": [r"\breligi[ãa]o\b", r"\bpar[óo]quia\b", r"\bmesquita\b", r"\bsinagoga\b", r"\bromaria\b.*\bconflito\b"],
    "orientacao_sexual": [r"\bg[áa]y\b", r"\bl[ée]sbica\b", r"\bhomo\b", r"\bqueer\b"],
    "identidade_genero": [r"\btrans\b", r"\bg[ée]nero\b.*\bidentidade\b", r"\bn[ãa]o bin[áa]ri[oa]\b"],
    "origem_racial_etnica": [r"\bracial\b", r"\b[ée]tnic[oa]\b", r"\bimigrante\b", r"\bracismo\b", r"\bcigano\b"],
    "opiniao_politica": [r"\bpartido\b", r"\bpresidencial\b", r"\bmilitant\b", r"\bideologia\b"],
    "filiacao_sindical": [r"\bsindicato\b", r"\bsindical\b"],
    "violencia": [r"\bviol[êe]ncia\b", r"\bagress[ãa]o\b", r"\bmaus[- ]tratos\b", r"\bamea[çc]a\b"],
    "autoagressao": [r"\bsuic[íi]di\b", r"\bauto[- ]agress[ãa]o\b", r"\bauto[- ]les[ãa]o\b"],
    "denuncia_identificavel": [r"\bdenunci\b", r"\bqueixa\b.*\bcontra\b"],
    "conflito_comunitario": [r"\bconflito\b", r"\bdisputa\b.*\bvizinh\b", r"\btens[ãa]o\b.*\bcomunidad\b"],
    "acusacao_pessoa": [r"\bacus\b", r"\bcorrupt\b", r"\bfraud\b"],
}

# ----------------------------------------------------------------------------
# As 5 camadas de leitura (secção 4) — heurística de sinal; a hipótese final
# pode ser refinada pelo modelo local (comando `hipotese`).
# ----------------------------------------------------------------------------
CAMADAS = {
    "humana": [r"\bsolid[ãa]o\b", r"\bmedo\b", r"\bvergonha\b", r"\bexclus[ãa]o\b", r"\bfalta\b",
               r"\bnecessidade\b", r"\bcuidado\b", r"\bperten[çc]a\b", r"\bencontro\b", r"\bv[íi]nculo\b"],
    "territorial": [r"\bpra[çc]a\b", r"\brua\b", r"\bbanco\b", r"\bparque\b", r"\bacessibilidad\b",
                    r"\bbarreira\b", r"\brota\b", r"\bcircula[çc][ãa]o\b", r"\bsombra\b", r"\bfric[çc][ãa]o\b"],
    "documental": [r"\bata\b", r"\bdelibera[çc][ãa]o\b", r"\baviso\b", r"\bplano\b", r"\bdi[áa]rio\b",
                   r"\bof[íi]cio\b", r"\bfonte\b", r"\bdocumento\b"],
    "artistica": [r"\bfesta\b", r"\blenda\b", r"\bmem[óo]ria\b", r"\bpatrim[óo]nio\b", r"\bperformance\b",
                  r"\bobra\b", r"\britual\b", r"\bjogo\b", r"\bassombro\b", r"\bnarrativa\b"],
    "cientifica": [r"\bevid[êe]ncia\b", r"\bhip[óo]tese\b", r"\bmetodologia\b", r"\bvalida[çc][ãa]o\b",
                   r"\bincerteza\b", r"\bestudo\b", r"\brefer[êe]ncia\b"],
}

# Matriz de 3 caminhos (secção 7) — templates por camada dominante
MATRIZ_CAMINHOS = {
    "humana": {
        "cuidado_imediato": "Escuta qualificada e convite a atividade próxima (sem exposição pública).",
        "resposta_territorial": "Microprograma ou mesa de encontro no espaço onde a situação vive.",
        "documentacao_financiamento": "Cruzar com junta, biblioteca, associação local ou programa de inclusão; abrir dossiê de candidatura.",
    },
    "territorial": {
        "cuidado_imediato": "Intervenção de baixo custo no espaço (banco, sombra, acesso, limpeza).",
        "resposta_territorial": "Proposta de microinfraestrutura à junta/câmara (praça, rota, acessibilidade).",
        "documentacao_financiamento": "Registo fotográfico sem pessoas + sinal documental em dossiê territorial.",
    },
    "documental": {
        "cuidado_imediato": "Nota de cuidado: verificar o que o documento já resolve antes de agir.",
        "resposta_territorial": "Transformar a fonte em sinal territorial (ficha, mapa, devolução pública).",
        "documentacao_financiamento": "Arquivar com [FONTE:] e ligar a financiamento/compras públicas interoperáveis.",
    },
    "artistica": {
        "cuidado_imediato": "Proposta artística de baixo custo que acolha a situação sem a nomear.",
        "resposta_territorial": "Ação artística ou oficina comunitária no território.",
        "documentacao_financiamento": "Ficha artística + registo de património imaterial (Partitura de Recolha FALA).",
    },
    "cientifica": {
        "cuidado_imediato": "Declarar limites e incerteza; não agir sobre hipótese sem validação (R-G1).",
        "resposta_territorial": "Consulta comunitária para testar a hipótese no território.",
        "documentacao_financiamento": "Dossiê com referências e metodologia; candidatura a financiamento.",
    },
}


def agora():
    return _dt.datetime.now().isoformat(timespec="seconds")


# ----------------------------------------------------------------------------
# Persistência
# ----------------------------------------------------------------------------
def _carregar(caminho, default):
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    return default


def _gravar(caminho, dados):
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def _auditar(registo):
    with open(F_AUDITORIA, "a", encoding="utf-8") as f:
        f.write(json.dumps(registo, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------
# Núcleo de risco (gate)
# ----------------------------------------------------------------------------
def classificar_sensibilidade(texto):
    """Devolve (lista_de_categorias, nivel). Nível: 'alto' → revisão humana
    obrigatória; 'medio' → precisa consentimento/anonimização; 'baixo' →
    pode seguir triagem normal."""
    low = texto.lower()
    detetadas = []
    for cat, padroes in CATEGORIAS_SENSIVEIS.items():
        for p in padroes:
            if re.search(p, low):
                detetadas.append(cat)
                break
    if any(c in detetadas for c in ("menores", "saude", "violencia", "autoagressao",
                                    "denuncia_identificavel", "acusacao_pessoa")):
        return detetadas, "alto"
    if detetadas:
        return detetadas, "medio"
    return [], "baixo"


# ----------------------------------------------------------------------------
# Leitura por camadas (heurística)
# ----------------------------------------------------------------------------
def ler_camadas(texto):
    low = texto.lower()
    sinais = {}
    for camada, padroes in CAMADAS.items():
        n = sum(1 for p in padroes if re.search(p, low))
        sinais[camada] = n
    dominante = max(sinais, key=sinais.get) if any(sinais.values()) else "documental"
    return sinais, dominante


# ----------------------------------------------------------------------------
# Ingestão (secções 3, 8, 10)
# ----------------------------------------------------------------------------
def ingest(texto, territorio="", freguesia="", municipio="", origem="voluntaria",
           consentimento=False):
    eid = "BR-" + uuid.uuid4().hex[:10]
    categorias, nivel = classificar_sensibilidade(texto)
    sinais, dominante = ler_camadas(texto)

    # Estado inicial conforme o gate (secção 5 + 9)
    if nivel == "alto":
        estado = "revisao_humana"
    elif nivel == "medio":
        estado = "sensivel" if consentimento else "precisa_consentimento"
    else:
        estado = "triagem"

    # Registo PÚBLICO (secção 10 — só campos públicos)
    publico = _carregar(F_PUBLICO, {})
    publico[eid] = {
        "id": eid, "data": agora(),
        "territorio": territorio, "freguesia": freguesia, "municipio": municipio,
        "camada": dominante, "dispositivo": "browser_leitura_governada",
        "resumo_publicavel": None,  # só depois de revisão humana
        "tema": None, "tipo_acao_sugerida": None,
        "estado": estado, "nivel_sensibilidade": nivel,
        "fonte": origem, "nivel_anonimizacao": "pendente",
        "data_revisao": None, "sinais_camadas": sinais,
    }
    _gravar(F_PUBLICO, publico)

    # Registo PRIVADO (texto bruto + categoria sensível; nunca no GitHub/índice)
    privado = _carregar(F_PRIVADO, {})
    privado[eid] = {
        "id": eid, "texto_bruto": texto,
        "categorias_sensiveis": categorias,
        "consentimento": consentimento, "notas_internas": "",
        "risco": nivel, "revisor": None, "decisao": None,
        "motivo_bloqueio": None, "encaminhamento": None,
    }
    _gravar(F_PRIVADO, privado)

    _auditar({"quando": agora(), "acao": "ingest", "id": eid, "estado": estado,
              "nivel": nivel, "categorias": categorias, "camada": dominante})
    return eid, estado, nivel, categorias, dominante


# ----------------------------------------------------------------------------
# Revisão humana (validação soberana — secção 11)
# ----------------------------------------------------------------------------
DECISOES = {
    "publicar": "publicavel",
    "bloquear": "nao_publicavel",
    "anonimizar": "precisa_anonimizacao",
    "encaminhar": "encaminhar",
    "territorial": "proposta_territorial",
    "dossie": "dossie",
    "artistica": "acao_artistica",
    "arquivar": "arquivar_sem_publicar",
}


def revisar(eid, decisao, resumo=None, revisor=None):
    publico = _carregar(F_PUBLICO, {})
    privado = _carregar(F_PRIVADO, {})
    if eid not in publico:
        sys.exit(f"Entrada {eid} não encontrada.")
    if decisao not in DECISOES:
        sys.exit(f"Decisão inválida. Válidas: {', '.join(DECISOES)}")
    estado = DECISOES[decisao]
    publico[eid]["estado"] = estado
    publico[eid]["data_revisao"] = agora()
    if resumo and estado == "publicavel":
        publico[eid]["resumo_publicavel"] = resumo
        publico[eid]["nivel_anonimizacao"] = "revisado"
    privado[eid]["decisao"] = decisao
    privado[eid]["revisor"] = revisor or "humano"
    _gravar(F_PUBLICO, publico)
    _gravar(F_PRIVADO, privado)
    _auditar({"quando": agora(), "acao": "revisao", "id": eid,
              "decisao": decisao, "revisor": privado[eid]["revisor"]})
    return estado


# ----------------------------------------------------------------------------
# Matriz de 3 caminhos (secção 7)
# ----------------------------------------------------------------------------
def caminhos(eid):
    publico = _carregar(F_PUBLICO, {})
    if eid not in publico:
        sys.exit(f"Entrada {eid} não encontrada.")
    camada = publico[eid]["camada"]
    m = MATRIZ_CAMINHOS[camada]
    return {
        "id": eid, "camada_dominante": camada,
        "caminho_cuidado_imediato": m["cuidado_imediato"],
        "caminho_resposta_territorial": m["resposta_territorial"],
        "caminho_documentacao_financiamento": m["documentacao_financiamento"],
        "nota": "Hipóteses de leitura, não veredictos (secção 6). Se a situação "
                "for sensível, o caminho é mediação segura e NÃO exposição pública.",
    }


# ----------------------------------------------------------------------------
# Hipótese via Ollama local (opcional; regras R-G1..R-G6 no prompt)
# ----------------------------------------------------------------------------
SYSTEM_BROWSER = (
    "És o Browser de Leitura Governada da MILK IA. Lês SITUAÇÕES, nunca classificas "
    "pessoas. O output correto não é 'esta pessoa é X', é 'há uma situação que pode "
    "exigir mediação, cuidado, encaminhamento ou resposta cultural'. Regras: "
    "R-G1 nunca inventes factos, fontes ou dados; R-G2 sem bajulação; R-G3 não imponhas "
    "constelações, sugere; R-G4 se não souberes, declara incerteza; R-G6 honra o silêncio "
    "quando a proteção o exigir. A IA é assistiva: a decisão é sempre humana. "
    "Responde em pt-PT, com: (1) hipótese de leitura em 2-3 frases; (2) a matriz de "
    "3 caminhos (cuidado imediato, resposta territorial, documentação/financiamento); "
    "(3) um checklist de risco; (4) uma pergunta-resíduo para validação humana."
)


def hipotese(eid):
    publico = _carregar(F_PUBLICO, {})
    privado = _carregar(F_PRIVADO, {})
    if eid not in privado:
        sys.exit(f"Entrada {eid} não encontrada.")
    entrada = publico.get(eid, {})
    texto = privado[eid]["texto_bruto"]
    try:
        import urllib.request
        corpo = json.dumps({
            "model": "mistral:latest",
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_BROWSER},
                {"role": "user", "content":
                    f"Camada dominante: {entrada.get('camada')}. "
                    f"Território: {entrada.get('municipio')} / {entrada.get('freguesia')}. "
                    f"Nível de sensibilidade: {entrada.get('nivel_sensibilidade')} "
                    f"(categorias: {', '.join(privado[eid]['categorias_sensiveis']) or 'nenhuma'}). "
                    f"Texto da entrada:\n\n{texto}"},
            ],
        }).encode("utf-8")
        req = urllib.request.Request("http://localhost:11434/api/chat",
                                     data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read().decode("utf-8"))
        out = resp.get("message", {}).get("content", "")
        _auditar({"quando": agora(), "acao": "hipotese", "id": eid, "motor": "ollama"})
        return out
    except Exception as e:
        m = caminhos(eid)
        return ("[Ollama indisponível — hipótese heurística]\n\n"
                f"Erro: {e}\n\nMatriz de caminhos:\n{json.dumps(m, ensure_ascii=False, indent=2)}")


# ----------------------------------------------------------------------------
# Integração com o grafo neuronal (grafo_milk.json do milk_neural.py)
# ----------------------------------------------------------------------------
def sincronizar_grafo():
    """Adiciona nós 'situacao' e arestas de menção ao grafo do milk_neural.
    Só entram entradas NÃO sensíveis ou já revisadas como publicáveis —
    o cofre suíço aplicado ao grafo (secções 10 e 12)."""
    publico = _carregar(F_PUBLICO, {})
    grafo = _carregar(F_GRAFO, {"nos": {}, "arestas": []})
    conceitos = [n for n, d in grafo.get("nos", {}).items()
                 if isinstance(d, dict) and d.get("tipo") == "conceito"]
    adicionadas = 0
    for eid, e in publico.items():
        if e["estado"] not in ("publicavel", "proposta_territorial", "acao_artistica", "dossie"):
            continue  # nada sensível entra no grafo público
        if eid not in grafo["nos"]:
            grafo["nos"][eid] = {
                "tipo": "situacao", "camada": e["camada"],
                "territorio": e.get("municipio") or e.get("territorio"),
                "freguesia": e.get("freguesia"), "estado": e["estado"],
            }
            alvo = e["camada"]
            if alvo not in grafo["nos"]:
                grafo["nos"][alvo] = {"tipo": "camada"}
            grafo["arestas"].append({"de": eid, "para": alvo, "tipo": "camada"})
            for c in conceitos:
                grafo["arestas"].append({"de": eid, "para": c, "tipo": "mencao"})
            adicionadas += 1
    _gravar(F_GRAFO, grafo)
    _auditar({"quando": agora(), "acao": "grafo", "nos_adicionados": adicionadas})
    return adicionadas


# ----------------------------------------------------------------------------
# Exportação pública (só campos públicos; nada do ficheiro privado sai)
# ----------------------------------------------------------------------------
def exportar_publico():
    publico = _carregar(F_PUBLICO, {})
    saida = [e for e in publico.values() if e["estado"] == "publicavel"]
    for e in saida:
        e.pop("sinais_camadas", None)
    destino = os.path.join(BASE, "saida_publica.json")
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=2)
    _auditar({"quando": agora(), "acao": "exportar_publico", "n": len(saida)})
    return destino, len(saida)


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Browser de Leitura Governada MILK/Atlas")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ingest")
    p.add_argument("--texto", help="caminho do ficheiro .txt da entrada")
    p.add_argument("--stdin", action="store_true", help="ler texto do stdin")
    p.add_argument("--territorio", default="")
    p.add_argument("--freguesia", default="")
    p.add_argument("--municipio", default="")
    p.add_argument("--origem", default="voluntaria")
    p.add_argument("--consentimento", action="store_true")

    p = sub.add_parser("listar")
    p.add_argument("--estado", default=None)

    p = sub.add_parser("revisar")
    p.add_argument("id")
    p.add_argument("--decisao", required=True)
    p.add_argument("--resumo", default=None)
    p.add_argument("--revisor", default=None)

    for nome in ("caminhos", "hipotese"):
        p = sub.add_parser(nome)
        p.add_argument("id")

    sub.add_parser("grafo")
    sub.add_parser("exportar_publico")

    p = sub.add_parser("auditoria")
    p.add_argument("--id", default=None)

    a = ap.parse_args()

    if a.cmd == "ingest":
        if a.stdin:
            texto = sys.stdin.read()
        elif a.texto:
            with open(a.texto, encoding="utf-8-sig") as f:
                texto = f.read()
        else:
            sys.exit("Indica --texto FICHEIRO ou --stdin.")
        eid, estado, nivel, cats, camada = ingest(
            texto, a.territorio, a.freguesia, a.municipio, a.origem, a.consentimento)
        print(f"id={eid}\nestado={estado}\nnivel_sensibilidade={nivel}")
        print(f"categorias_sensiveis={cats or 'nenhuma'}\ncamada_dominante={camada}")
        if estado == "revisao_humana":
            print("⚠ Núcleo de risco ativado: NÃO publicar. Escalado a revisão humana.")
        print(f"Próximo: python milk_browser.py caminhos {eid}")

    elif a.cmd == "listar":
        publico = _carregar(F_PUBLICO, {})
        for e in sorted(publico.values(), key=lambda x: x["data"]):
            if a.estado and e["estado"] != a.estado:
                continue
            print(f"{e['id']}  {e['data']}  {e['estado']:<24} {e['camada']:<12} "
                  f"{e.get('municipio') or e.get('territorio') or '-'}")

    elif a.cmd == "revisar":
        print("novo_estado=" + revisar(a.id, a.decisao, a.resumo, a.revisor))

    elif a.cmd == "caminhos":
        print(json.dumps(caminhos(a.id), ensure_ascii=False, indent=2))

    elif a.cmd == "hipotese":
        print(hipotese(a.id))

    elif a.cmd == "grafo":
        n = sincronizar_grafo()
        print(f"grafo_milk.json sincronizado: {n} nós situacao adicionados "
              f"(só entradas publicáveis — cofre suíço).")

    elif a.cmd == "exportar_publico":
        destino, n = exportar_publico()
        print(f"{n} entradas publicáveis exportadas para {destino}")

    elif a.cmd == "auditoria":
        if not os.path.exists(F_AUDITORIA):
            print("(sem registos)")
            return
        with open(F_AUDITORIA, encoding="utf-8") as f:
            for linha in f:
                r = json.loads(linha)
                if a.id and r.get("id") != a.id:
                    continue
                print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
