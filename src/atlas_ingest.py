# -*- coding: utf-8 -*-
"""
Atlas Vivo MILK — atlas_ingest.py
Aresta 1: PORTA -> CEREBRO.

Le as submissões do Atlas Vivo (exportadas da spreadsheet do Google em
CSV/TSV) e ingere-as no cerebro local da MILK IA, pelo milk_browser,
passando depois pelo gate_milk. 100% local, 100% offline: nenhum texto
viaja para nenhuma plataforma. O texto bruto fica no cofre suico do
browser (.browser_privado), como manda a lei do projeto.

PROTOCOLO NEURODIVERGENTE: um comando so.

USO (PowerShell, dentro de C:\\Users\\Utilizador\\MILK_AI_STATE_CANONICO\\src):

    python atlas_ingest.py                       -> LEITURA SEGURA (dry-run): mostra o que encontrou, nao ingere nada
    python atlas_ingest.py --executar            -> ingere de facto as entradas novas
    python atlas_ingest.py --pasta CAMINHO       -> pasta alternativa (padrao: .\\ATLAS_ENTRADAS)

FLUXO DE CADA ENTRADA:
    1. Ler linha do CSV (campos do Codigo.gs: id_entrada, programa_slug, titulo, texto_principal, etc.)
    2. So ingere se consent_internal = SIM/TRUE (a rececao interna foi autorizada)
    3. Chama: python milk_browser.py ingest "<texto>"   -> cria entrada BR-... no cofre suico
    4. Chama: python gate_milk.py BR-...                 -> regista o veredicto G0-G10
    5. Marca o id_entrada no registo local (atlas_ingest_processados.json) -> nunca re-ingere (idempotente)

DE ONDE VEM O CSV:
    Na spreadsheet do Atlas (id 1WPyQ5ALgS-GxiGE1NeEQJ6Zk2sR4uYsJ-_jOW-jkopQ):
    abrir a folha ENTRADAS_BRUTAS ou ENTRADAS_EDITORIAIS ou REVISAO_INTERNA
    -> Ficheiro -> Transferir -> Valores separados por virgulas (.csv)
    -> guardar o ficheiro dentro da pasta ATLAS_ENTRADAS (pode ser mais que um; aceita ; ou ,)

Licenca: EUPL-1.2 (como o resto do nucleo MILK).
Autor da arquitetura e do instrumento: Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer), Associacao MILK.
"""

import csv
import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime

# ----------------------------- CONFIG ---------------------------------

PASTA_PADRAO = "ATLAS_ENTRADAS"
FICHEIRO_REGISTO = "atlas_ingest_processados.json"
MILK_BROWSER = "milk_browser.py"
GATE_MILK = "gate_milk.py"

CAMPOS_TEXTO_PRINCIPAL = ["texto_principal", "memory_text", "texto"]
CAMPOS_ALIASES = {
    "id_entrada": ["id_entrada", "id", "entry_id"],
    "programa_slug": ["programa_slug", "programa"],
    "titulo": ["titulo", "titulo_publico"],
    "texto_principal": CAMPOS_TEXTO_PRINCIPAL,
    "fonte_oral": ["fonte_oral"],
    "rua_ou_toponimo": ["rua_ou_toponimo"],
    "frase_curta_publica": ["frase_curta_publica"],
    "freguesia": ["freguesia", "territory"],
    "municipio": ["municipio", "municipality", "concelho"],
    "distrito": ["distrito", "district"],
    "age_band": ["age_band"],
    "consent_internal": ["consent_internal", "consentimento_interno"],
    "consent_public": ["consent_public", "consentimento_publicacao"],
    "estado_revisao": ["estado_revisao", "status_publicacao"],
}
VALORES_SIM = {"sim", "true", "1", "yes", "ok", "ativo", "publicado", "validado", "aprovado"}

# --------------------------- FUNCOES BASE -----------------------------


def agora_iso():
    return datetime.now().isoformat(timespec="seconds")


def limpar(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def normalizar_chave(v):
    v = limpar(v).lower()
    import unicodedata
    v = unicodedata.normalize("NFD", v)
    v = "".join(c for c in v if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", v).strip("_")


def carregar_registo():
    if os.path.exists(FICHEIRO_REGISTO):
        try:
            with io.open(FICHEIRO_REGISTO, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def guardar_registo(reg):
    with io.open(FICHEIRO_REGISTO, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)


def campo(obj, nome):
    """Devolve o valor do primeiro alias presente e nao vazio."""
    for alias in CAMPOS_ALIASES.get(nome, [nome]):
        for k, v in obj.items():
            if normalizar_chave(k) == normalizar_chave(alias) and limpar(v):
                return v
    return ""


def e_sim(v):
    return limpar(v).lower() in VALORES_SIM


# --------------------------- LEITURA DE CSV ---------------------------


def ler_csv_com_delimitadores(caminho):
    """Le CSV aceitando ; ou , ou tab (exportacoes pt-PT e EN)."""
    with io.open(caminho, "r", encoding="utf-8-sig", errors="replace") as f:
        conteudo = f.read()
    for delim in [";", ",", "\t"]:
        try:
            linhas = list(csv.DictReader(io.StringIO(conteudo), delimiter=delim))
        except Exception:
            continue
        if not linhas:
            continue
        primeira = linhas[0]
        chaves_validas = sum(
            1 for k in primeira.keys() if k and normalizar_chave(k)
        )
        if chaves_validas >= 3:
            return linhas
    return []


def recolhar_entradas(pasta):
    """Devolve [(ficheiro, linha, num_linha), ...] de todas as entradas."""
    entradas = []
    if not os.path.isdir(pasta):
        return entradas
    for nome in sorted(os.listdir(pasta)):
        if not nome.lower().endswith((".csv", ".tsv", ".txt")):
            continue
        caminho = os.path.join(pasta, nome)
        for i, linha in enumerate(ler_csv_com_delimitadores(caminho), start=2):
            if any(limpar(v) for v in linha.values() if v):
                entradas.append((nome, linha, i))
    return entradas


# ------------------------- TEXTO DA ENTRADA ---------------------------


def compor_texto(obj):
    """Compoe o texto que entra no browser. O texto bruto fica no cofre
    suico; aqui juntamos contexto territorial com rotulos claros."""
    partes = []

    titulo = limpar(campo(obj, "titulo"))
    texto = limpar(campo(obj, "texto_principal"))
    fonte = limpar(campo(obj, "fonte_oral"))
    rua = limpar(campo(obj, "rua_ou_toponimo"))
    frase = limpar(campo(obj, "frase_curta_publica"))
    prog = limpar(campo(obj, "programa_slug"))
    freg = limpar(campo(obj, "freguesia"))
    mun = limpar(campo(obj, "municipio"))
    dis = limpar(campo(obj, "distrito"))
    idade = limpar(campo(obj, "age_band"))

    if prog:
        partes.append("[programa: %s]" % prog)
    if titulo:
        partes.append("[titulo: %s]" % titulo)
    partes.append("[origem: atlas_vivo_web]")
    local = " · ".join(x for x in [freg, mun, dis] if x)
    if local:
        partes.append("[territorio: %s]" % local)
    if rua:
        partes.append("[lugar: %s]" % rua)
    if fonte:
        partes.append("[fonte_oral: %s]" % fonte)
    if idade:
        partes.append("[faixa_etaria: %s]" % idade)
    partes.append("")  # separador
    partes.append(texto or frase or "(entrada sem texto principal)")
    if frase and frase != texto:
        partes.append("[frase_curta_publica: %s]" % frase)
    return "\n".join(partes)


# ----------------------- CHAMADAS AO NUCLEO --------------------------


def correr(comando, timeout=300):
    try:
        p = subprocess.run(
            [sys.executable] + comando,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def extrair_id_browser(saida):
    """Procura BR-... na saida do milk_browser."""
    m = re.search(r"BR-[0-9]{8,}-[0-9a-f]+", saida)
    return m.group(0) if m else ""


def ingerir_entrada(obj, executar):
    texto = compor_texto(obj)
    id_entrada = limpar(campo(obj, "id_entrada"))

    if executar:
        if not os.path.exists(MILK_BROWSER):
            return {"ok": False, "erro": "milk_browser.py nao encontrado na pasta atual"}
        rc, saida = correr([MILK_BROWSER, "ingest", texto])
        id_browser = extrair_id_browser(saida)
        veredicto = ""
        if id_browser and os.path.exists(GATE_MILK):
            grc, gsaida = correr([GATE_MILK, id_browser])
            mm = re.search(r"(publicar|revisao_humana|precisa_consentimento|precisa_anonimizacao|nao_publicar)", gsaida)
            veredicto = mm.group(1) if mm else "ver_gate_manual"
        return {
            "ok": rc == 0 and bool(id_browser),
            "id_entrada": id_entrada,
            "id_browser": id_browser,
            "veredicto_gate": veredicto,
            "saida": saida.strip()[:500],
        }
    return {"ok": True, "id_entrada": id_entrada, "dry_run": True}


# ------------------------------ MAIN ----------------------------------


def main():
    pasta = PASTA_PADRAO
    executar = "--executar" in sys.argv

    if "--pasta" in sys.argv:
        pasta = sys.argv[sys.argv.index("--pasta") + 1]

    print("=" * 62)
    print("ATLAS_INGEST — Porta do Atlas Vivo -> Cerebro da MILK IA")
    print("Pasta: %s   |   Modo: %s" % (pasta, "EXECUTAR" if executar else "LEITURA SEGURA (dry-run)"))
    print("=" * 62)

    if not os.path.isdir(pasta):
        print("A pasta '%s' ainda nao existe. Cria-a e la dentro guarda" % pasta)
        print("os CSV exportados da spreadsheet (Ficheiro -> Transferir -> CSV).")
        return

    entradas = recolhar_entradas(pasta)
    if not entradas:
        print("Nenhuma entrada encontrada na pasta. Exporta um CSV primeiro.")
        return

    registo = carregar_registo()
    novas, saltadas_sem_consentimento, ja_feitas = [], [], 0

    for nome, linha, num in entradas:
        id_entrada = limpar(campo(linha, "id_entrada")) or ("%s#%s" % (nome, num))
        if id_entrada in registo:
            ja_feitas += 1
            continue
        if not e_sim(campo(linha, "consent_internal")):
            saltadas_sem_consentimento.append(id_entrada)
            continue
        novas.append((nome, linha, num, id_entrada))

    print("Entradas no CSV: %d  |  ja ingeridas: %d  |  sem consentimento interno: %d  |  NOVAS: %d"
          % (len(entradas), ja_feitas, len(saltadas_sem_consentimento), len(novas)))

    if not novas:
        print("Nada novo para ingerir. O cerebro esta em dia. (amor: nada repetido)")
        return

    for nome, linha, num, id_entrada in novas:
        res = ingerir_entrada(linha, executar)
        if executar:
            if res.get("ok"):
                registo[id_entrada] = {
                    "id_browser": res.get("id_browser", ""),
                    "veredicto_gate": res.get("veredicto_gate", ""),
                    "ficheiro": nome,
                    "linha": num,
                    "ingerido_em": agora_iso(),
                }
                print("  [OK] %s  ->  %s  (gate: %s)"
                      % (id_entrada, res.get("id_browser", "?"), res.get("veredicto_gate", "?")))
            else:
                print("  [ERRO] %s -> %s" % (id_entrada, res.get("saida", "")[:200]))
        else:
            previa = compor_texto(linha)
            print("-" * 62)
            print("[NOVA] %s (%s, linha %d)" % (id_entrada, nome, num))
            print(previa[:400] + ("..." if len(previa) > 400 else ""))

    if executar:
        guardar_registo(registo)
        print("-" * 62)
        print("Concluido. Registo atualizado em %s." % FICHEIRO_REGISTO)
        print("As entradas estao agora na fila de revisao do browser — a tua")
        print("revisao humana continua soberana: 'python milk_browser.py listar'.")
    else:
        print("-" * 62)
        print("Isto e o que sera ingerido. Para executar de facto:")
        print("    python atlas_ingest.py --executar")


if __name__ == "__main__":
    main()