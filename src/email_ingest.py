# -*- coding: utf-8 -*-
"""
Atlas Vivo MILK — email_ingest.py  (v2)
Aresta 2: EMAIL -> CEREBRO.  VARIAS CAIXAS + FILTRO "SO HUMANOS" + DESDE-HOJE.

Novidades da v2:
  - Le VARIAS caIXAS de uma vez (milk@, eduardo@, nuno@, e gmails quando quiseres)
  - FILTRO "SO HUMANOS": emails de robos/plataformas (github, cloudinary,
    newsletters, noreply...) sao DESCARTADOS SEM ENTRAR no cerebro
  - COMANDO UNICO --desde-hoje: marca tudo o que ja esta na caixa como
    "ja visto" SEM ingerir nada. A partir dai, so ingere o que chegar de novo.
    (Nao precisas de marcar nada como lido no webmail!)

USO (PowerShell, em C:\\Users\\Utilizador\\MILK_AI_STATE_CANONICO\\src):

    python email_ingest.py                 -> LEITURA SEGURA (dry-run)
    python email_ingest.py --executar      -> ingere de facto os emails novos validos
    python email_ingest.py --desde-hoje    -> UMA VEZ SO: esquece todo o historico antigo
                                               (nao ingere nada, so poe a linha de partida)

FICHEIRO .env (na pasta src; passwords SO aqui, nunca em conversas):
    MILK_EMAIL_1=milk@associacaomilk.pt|a-password-1|mail.associacaomilk.pt
    MILK_EMAIL_2=eduardo@associacaomilk.pt|a-password-2|mail.associacaomilk.pt
    MILK_EMAIL_3=nuno@associacaomilk.pt|a-password-3|mail.associacaomilk.pt
    (para os gmails, mais tarde: precisa "password de aplicacao" do Google)

Principios inalteraveis: 100% local; texto bruto no cofre suico; nao apaga
nada do servidor; idempotente; revisao humana soberana.

Licenca: EUPL-1.2. Arquitetura e instrumento: Eduardo Mauricio Vieira
Cabral e Araujo (Eduardo Mauer), Associacao MILK.
"""

import imaplib
import email
import email.header
import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# ----------------------------- CONFIG ---------------------------------

FICHEIRO_REGISTO = "email_ingest_processados.json"
MILK_BROWSER = "milk_browser.py"
GATE_MILK = "gate_milk.py"

# --- FILTRO "SO HUMANOS" ---

# Remetentes de robos (descartados SEMPRE, antes de qualquer outra analise):
ROBOS = [
    "noreply", "no-reply", "donotreply", "newsletter", "notifications@",
    "insider@github.com", "@github.com", "wikimedia.org", "mg.deepnote.com",
    "apify.com", "fireflies.ai", "cloudinary.com", "vercel.com",
    "mail.bria.ai", "getresponse", "linkedin.com", "facebook.com",
    "instagram.com", "twitter.com", "x.com", "youtube.com", "tiktok.com",
    "zoom.us", "dropbox.com", "trello.com", "slack.com", "notion.so",
    "canva.com", "mailchimp", "sendgrid", "hubspot", "mailgun",
    "amazon.com", "microsoft.com", "apple.com", "google.com",
    "geral@strongstep.pt", "ptservidor.pt",
]

# Palavras no assunto/corpo que denunciam email automatico/publicitario:
ASSUNTOS_ROBO = [
    "unsubscribe", "cancelar subscricao", "ver como pagina web",
    "view this email", "newsletter", "welcome to", "confirm your email",
    "verifique o seu endereco", "verify your email", "confirmation code",
    "invited you", "has invited you", "action required",
]

# Dominios de confianca humana (entram SEMPRE):
DOMINIOS_AMIGOS = [
    ".pt", "junta", "freguesia", "camara", "cm-", "munici",
    "festas", "folklore", "folclore", "associacaomilk",
]

# --------------------------- FUNCOES BASE -----------------------------


def agora_iso():
    return datetime.now().isoformat(timespec="seconds")


def limpar(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def decodificar_cabecalho(valor):
    try:
        partes = email.header.decode_header(valor or "")
        out = []
        for texto, cod in partes:
            if isinstance(texto, bytes):
                out.append(texto.decode(cod or "utf-8", errors="replace"))
            else:
                out.append(texto)
        return limpar(" ".join(out))
    except Exception:
        return limpar(valor)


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


def extrair_texto(msg):
    """Corpo textual do email (ignora anexos e html quando ha alternativa)."""
    corpo = ""
    if msg.is_multipart():
        for parte in msg.walk():
            if parte.get_content_type() == "text/plain" and not parte.get_filename():
                try:
                    corpo += parte.get_payload(decode=True).decode(
                        parte.get_content_charset() or "utf-8", errors="replace")
                except Exception:
                    pass
    else:
        try:
            corpo = msg.get_payload(decode=True).decode(
                msg.get_content_charset() or "utf-8", errors="replace")
        except Exception:
            corpo = str(msg.get_payload())
    return corpo.strip()


def e_robo(remetente, assunto, corpo):
    """Verdadeiro = descartar. Um email so entra se parecer HUMANO REAL."""
    alvo = (remetente + " " + assunto).lower()
    for r in ROBOS:
        if r in alvo:
            return True
    for p in ASSUNTOS_ROBO:
        if p in alvo:
            return True
    # dominio amigo -> entra sempre (juntas, camaras, festas, .pt institucional)
    for d in DOMINIOS_AMIGOS:
        if d in remetente.lower():
            return False
    # corpo com html pesado e quase nenhum texto = quase certeza de maquina
    texto = limpar(corpo)
    if "<html" in corpo.lower()[:400] and len(texto) < 200:
        return True
    return False


# ----------------------- CHAMADAS AO NUCLEO --------------------------


def correr(comando, timeout=300):
    try:
        p = subprocess.run(
            [sys.executable] + comando,
            capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def extrair_id_browser(saida):
    m = re.search(r"BR-[0-9]{8,}-[0-9a-f]+", saida)
    return m.group(0) if m else ""


def ingerir_texto(texto):
    if not os.path.exists(MILK_BROWSER):
        return {"ok": False, "saida": "milk_browser.py nao encontrado"}
    rc, saida = correr([MILK_BROWSER, "ingest", texto])
    id_browser = extrair_id_browser(saida)
    veredicto = ""
    if id_browser and os.path.exists(GATE_MILK):
        _, gsaida = correr([GATE_MILK, id_browser])
        mm = re.search(r"(publicar|revisao_humana|precisa_consentimento|precisa_anonimizacao|nao_publicar)", gsaida)
        veredicto = mm.group(1) if mm else "ver_gate_manual"
    return {"ok": rc == 0 and bool(id_browser), "id_browser": id_browser,
            "veredicto": veredicto, "saida": saida.strip()[:400]}


# --------------------------- CAIXAS (.env) ----------------------------


def ler_caixas():
    """Le MILK_EMAIL_1..N do .env: user|password|imap_host"""
    caixas = []
    for i in range(1, 9):
        linha = os.environ.get("MILK_EMAIL_%d" % i, "").strip()
        if not linha:
            continue
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) >= 2:
            user = partes[0]
            pw = partes[1]
            host = partes[2] if len(partes) >= 3 else "mail.%s" % user.split("@")[-1]
            caixas.append({"user": user, "pass": pw, "host": host})
    return caixas


# ------------------------------ MAIN ----------------------------------


def processar_caixa(caixa, registo, executar, desde_hoje):
    user, pw, host = caixa["user"], caixa["pass"], caixa["host"]
    print("-" * 62)
    print("CAIXA: %s  (%s)" % (user, host))

    try:
        mail = imaplib.IMAP4_SSL(host, 993)
        mail.login(user, pw)
        mail.select("INBOX", readonly=(not executar))
    except Exception as e:
        print("  [ERRO DE LIGACAO] %s" % e)
        return

    try:
        tipo, dados = mail.search(None, "UNSEEN")
    except Exception as e:
        print("  [ERRO] %s" % e)
        mail.logout()
        return

    ids = (dados[0] or b"").split()
    print("  Emails nao lidos: %d" % len(ids))

    novos_validos, descartados, ingeridos, erros = 0, 0, 0, 0

    for num in ids:
        try:
            _, dm = mail.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(dm[0][1])
        except Exception:
            erros += 1
            continue

        message_id = limpar(msg.get("Message-ID", "")) or ("IMAP-%s-%s" % (user, num.decode()))
        chave = "%s|%s" % (user, message_id)

        # -- DESDE-HOJE: registra como visto e segue (nao ingere NADA)
        if desde_hoje:
            registo[chave] = {"desde_hoje": True, "quando": agora_iso()}
            continue
        if chave in registo:
            continue

        assunto = decodificar_cabecalho(msg.get("Subject", ""))
        remetente = decodificar_cabecalho(msg.get("From", ""))
        data = limpar(msg.get("Date", ""))
        corpo = extrair_texto(msg)

        if not corpo or e_robo(remetente, assunto, corpo):
            descartados += 1
            registo[chave] = {"descartado": True, "remetente": remetente[:80], "quando": agora_iso()}
            continue

        novos_validos += 1
        texto = "\n".join([
            "[origem: email_atlas_vivo]",
            "[caixa: %s]" % user,
            "[remetente: %s]" % remetente,
            "[assunto: %s]" % (assunto or "(sem assunto)"),
            "[data_email: %s]" % data,
            "",
            corpo[:5000],
        ])

        if executar:
            res = ingerir_texto(texto)
            if res.get("ok"):
                registo[chave] = {
                    "id_browser": res.get("id_browser", ""),
                    "veredicto_gate": res.get("veredicto", ""),
                    "assunto": assunto, "remetente": remetente,
                    "ingerido_em": agora_iso(),
                }
                ingeridos += 1
                print("  [OK] \"%s\" -> %s (gate: %s)"
                      % (assunto[:50], res.get("id_browser", "?"), res.get("veredicto", "?")))
            else:
                erros += 1
                print("  [ERRO] \"%s\" -> %s" % (assunto[:50], res.get("saida", "")[:150]))
        else:
            print("  [NOVO VALIDO] De: %s | Assunto: %s" % (remetente, assunto))
            print("       Previa: %s" % limpar(corpo)[:180])

    if desde_hoje:
        print("  Historico antigo registado como visto. A partir de agora so o novo entra.")
    else:
        print("  Validos novos: %d | descartados (robos): %d | ingeridos: %d | erros: %d"
              % (novos_validos, descartados, ingeridos, erros))

    try:
        mail.logout()
    except Exception:
        pass


def main():
    executar = "--executar" in sys.argv
    desde_hoje = "--desde-hoje" in sys.argv

    print("=" * 62)
    print("EMAIL_INGEST v2 — Emails -> Cerebro da MILK IA")
    print("Modo: %s" % ("DESDE-HOJE (esquecer historico)" if desde_hoje
                        else ("EXECUTAR" if executar else "LEITURA SEGURA (dry-run)")))
    print("=" * 62)

    if load_dotenv:
        load_dotenv()
    else:
        print("[AVISO] Falta: pip install python-dotenv")
        return

    caixas = ler_caixas()
    if not caixas:
        print("[FALTA .env] Nenhuma caixa configurada. Exemplo no .env:")
        print("  MILK_EMAIL_1=milk@associacaomilk.pt|a-password|mail.associacaomilk.pt")
        return

    print("Caixas configuradas: %d" % len(caixas))
    registo = carregar_registo()

    for caixa in caixas:
        processar_caixa(caixa, registo, executar, desde_hoje)

    guardar_registo(registo)
    print("=" * 62)
    if desde_hoje:
        print("Concluido: linha de partida tracada em %d caixa(s)." % len(caixas))
        print("A partir de agora corre 'python email_ingest.py --executar'")
        print("sempre que quiseres ingerir o que foi chegando de novo.")
    elif executar:
        print("Registo atualizado em %s. Nada foi apagado do servidor." % FICHEIRO_REGISTO)
        print("Fila de revisao: 'python milk_browser.py listar' — revisao humana soberana.")
    else:
        print("LEITURA SEGURA concluida. Para ingerir de facto:")
        print("    python email_ingest.py --executar")
        print("Se ainda NUNCA corrieste o --desde-hoje, corre primeiro:")
        print("    python email_ingest.py --desde-hoje")


if __name__ == "__main__":
    main()