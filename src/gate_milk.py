# -*- coding: utf-8 -*-
"""
gate_milk.py — Gate unificado gate_milk G0-G10 (MILK IA, Associação MILK)
v2: aceita estado epistémico anotacao_humana; CLI procura IDs também nas
lojas do browser (entradas públicas + cofre suíço).
Data: 2026-09-22 | Licença: EUPL-1.2 (mesma do núcleo)

REGRAS DE OURO CUMPRIDAS:
- SÓ ACRESCENTA: não altera milk_neural.py, milk_browser.py nem desenho_seed.py.
- IA assistiva, nunca decisória (R-G1): o veredicto é recomendação explicável;
  a decisão soberana é humana (G10).
- 5 veredictos, nunca um "403" indiferenciado.
- Degradação graciosa: sem milk_neural, os gates dependentes ficam
  "indisponivel" e o nível final sobe para revisao_humana (precaução).

USO:
    python gate_milk.py <no_id>     # aceita IDs do grafo (no-...) e do browser (BR-...)
    python gate_milk.py <no_id> caminho/para/grafo_milk.json
    from gate_milk import avaliar_gate_milk
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from milk_neural import avaliar_gate_publicacao, avaliar_sensibilidade
    NEURAL_DISPONIVEL = True
except Exception:  # degradação graciosa — nunca quebrar o arranque
    NEURAL_DISPONIVEL = False

# ---------------------------------------------------------------------------
# Lei declarada no desenho do autor (desenho_seed.py, GATE_MILK) — fonte única
# ---------------------------------------------------------------------------
GATE_MILK_DESCRICOES = {
    "G0": "Integridade da fonte",
    "G1": "Classificação de acesso",
    "G2": "Dados pessoais/sensibilidade",
    "G3": "Direitos e licenças",
    "G4": "Segurança",
    "G5": "Epistemologia/evidência",
    "G6": "Semântica/anti-folclorização",
    "G7": "Interoperabilidade/schema",
    "G8": "Acessibilidade",
    "G9": "Publicabilidade",
    "G10": "Validação humana",
}

# 5 veredictos — nunca um "403" indiferenciado
VEREDICTOS = ("publicar", "revisao_humana", "precisa_consentimento",
              "precisa_anonimizacao", "nao_publicar")

# Padrões de segredo/credencial (mesma família do filtro do índice de ingestão)
_PADROES_SEGREDOS = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|passwd|pwd|"
    r"Bearer\s+[A-Za-z0-9\-._~+/]+=*|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|"
    r"(?:ftp|sftp|https?)://\S+:\S+@)"
)

# Sinais de folclorização (regra G6: o património não é pitoresco; é vivo)
_PADROES_FOLCLORIZACAO = re.compile(
    r"(?i)(pitoresc|exótic|típico\s+para\s+turist|folkloric[ao]\s+(?:show|para\s+turist)|"
    r"autêntic[oa]\s+para\s+(?:turist|fotos)|postcard)"
)

# Estados epistémicos válidos (do milk_neural/milk_browser, incluindo anotacao_humana)
_ESTADOS_EPISTEMICOS = {
    "facto_fonte", "leitura_situada", "teste_hipotese", "consenso_local",
    "insight_pratico", "conhecimento_encarnado", "proposicao_artistica",
    "proposicao_normativa", "anotacao_humana", "testemunho",
}
_NIVEIS_SENSIBILIDADE = {"baixo", "medio", "alto", "indisponivel"}


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Procura de nós nas lojas do browser (v2) — só lê, nunca escreve
# ---------------------------------------------------------------------------

def _procurar_no_browser(no_id: str) -> Optional[Dict[str, Any]]:
    """Procura o ID nas lojas do browser (entradas públicas + cofre suíço).
    Só lê — nunca escreve. Se encontrar, devolve a entrada como nó avaliável."""
    caminhos = [
        Path("browser_entradas_publicas.json"),
        Path(".browser_privado") / "entradas_privadas.json",
    ]
    for c in caminhos:
        if not c.exists():
            continue
        try:
            dados = json.loads(c.read_text(encoding="utf-8"))
        except Exception:
            continue
        entradas = dados if isinstance(dados, list) else dados.get("entradas", [])
        if isinstance(entradas, dict):  # formato dict id->entrada
            e = entradas.get(no_id)
            entradas = [e] if isinstance(e, dict) else []
        for e in entradas:
            if isinstance(e, dict) and (e.get("id") or e.get("id_entrada")) == no_id:
                no = dict(e)
                no.setdefault("id", no_id)
                no.setdefault("texto", e.get("texto_bruto") or e.get("resumo_publicavel") or "")
                no.setdefault("texto_publicavel", e.get("resumo_publicavel") or no["texto"])
                no.setdefault("proveniencia", e.get("fonte") or "milk_browser")
                # o gate_unificado já vivia na entrada — reaproveitá-lo no G1
                if isinstance(e.get("gate_unificado"), dict):
                    no["gate_unificado_da_entrada"] = e["gate_unificado"]
                no["origem_loja"] = str(c)
                return no
    return None


# ---------------------------------------------------------------------------
# Avaliação individual de cada G — cada função devolve:
#   {veredicto, detalhe, dono}
# Veredictos locais: "ok" | VEREDICTOS | "indisponivel"
# ---------------------------------------------------------------------------

def _g0_integridade_fonte(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G0: a fonte existe, é rastreável e tem proveniência."""
    prov = no.get("proveniencia") or no.get("fonte") or no.get("origem")
    if prov and str(prov).strip():
        return {"veredicto": "ok", "detalhe": f"proveniência: {prov}", "dono": "no.proveniencia"}
    if leitura and leitura.get("fonte"):
        return {"veredicto": "ok", "detalhe": f"fonte da leitura: {leitura['fonte']}", "dono": "leitura.fonte"}
    return {"veredicto": "revisao_humana",
            "detalhe": "sem proveniência declarada — a IA nunca inventa fonte (R-G1)",
            "dono": "no.proveniencia"}


def _g1_classificacao_acesso(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G1: o gate unificado do browser (13 categorias pt-PT + união com o neural)."""
    gu = None
    if leitura and isinstance(leitura.get("gate_unificado"), dict):
        gu = leitura["gate_unificado"]
    elif isinstance(no.get("gate_unificado_da_entrada"), dict):
        gu = no["gate_unificado_da_entrada"]  # entrada vinda do browser traz o seu próprio gate
    if gu is not None:
        nivel = gu.get("nivel_final", "indisponivel")
        categorias = gu.get("categorias", [])
        det = f"gate browser: nível {nivel}" + (f", categorias {categorias}" if categorias else "")
    else:
        nivel, det = "indisponivel", "leitura do browser ausente nesta chamada"
    if nivel == "alto":
        return {"veredicto": "nao_publicar", "detalhe": det, "dono": "milk_browser.gate_unificado"}
    if nivel == "medio":
        return {"veredicto": "precisa_consentimento", "detalhe": det, "dono": "milk_browser.gate_unificado"}
    if nivel == "baixo":
        return {"veredicto": "ok", "detalhe": det, "dono": "milk_browser.gate_unificado"}
    return {"veredicto": "indisponivel", "detalhe": det, "dono": "milk_browser.gate_unificado"}


def _g2_dados_pessoais(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G2: avaliar_sensibilidade() do milk_neural (15 categorias, natureza heurística)."""
    if not NEURAL_DISPONIVEL:
        return {"veredicto": "indisponivel", "detalhe": "milk_neural não importável", "dono": "milk_neural.avaliar_sensibilidade"}
    texto = no.get("texto_publicavel") or no.get("texto") or ""
    try:
        resultado = avaliar_sensibilidade(texto)
        nivel = resultado.get("nivel", "indisponivel") if isinstance(resultado, dict) else getattr(resultado, "nivel", "indisponivel")
    except Exception as exc:
        return {"veredicto": "indisponivel", "detalhe": f"erro: {exc}", "dono": "milk_neural.avaliar_sensibilidade"}
    if nivel == "alto":
        return {"veredicto": "nao_publicar", "detalhe": f"sensibilidade neural: {nivel}", "dono": "milk_neural.avaliar_sensibilidade"}
    if nivel == "medio":
        return {"veredicto": "precisa_anonimizacao", "detalhe": f"sensibilidade neural: {nivel}", "dono": "milk_neural.avaliar_sensibilidade"}
    return {"veredicto": "ok", "detalhe": f"sensibilidade neural: {nivel}", "dono": "milk_neural.avaliar_sensibilidade"}


def _g3_direitos_licencas(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G3: consentimento e licença. Sem consentimento explícito, não se publica dado de pessoa."""
    consent = no.get("consentimento") or no.get("consentimento_etico")
    licenca = no.get("licenca", "EUPL-1.2")  # licença padrão do núcleo
    if consent is True or str(consent).lower() in ("true", "sim", "yes", "concedido"):
        return {"veredicto": "ok", "detalhe": f"consentimento registado; licença {licenca}", "dono": "no.consentimento"}
    if consent is False or str(consent).lower() in ("false", "nao", "no", "recusado"):
        return {"veredicto": "nao_publicar", "detalhe": "consentimento recusado — soberania da pessoa", "dono": "no.consentimento"}
    # consentimento ausente: só é bloqueante se houver sinal de dado pessoal
    gu = None
    if leitura and isinstance(leitura.get("gate_unificado"), dict):
        gu = leitura["gate_unificado"]
    elif isinstance(no.get("gate_unificado_da_entrada"), dict):
        gu = no["gate_unificado_da_entrada"]
    sens = (gu or {}).get("nivel_final", "")
    if sens == "baixo":
        return {"veredicto": "ok", "detalhe": f"sem sinal de dado pessoal; licença {licenca}", "dono": "no.consentimento"}
    return {"veredicto": "precisa_consentimento", "detalhe": "consentimento ausente com sensibilidade > baixo", "dono": "no.consentimento"}


def _g4_seguranca(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G4: nenhum segredo/credencial entra no campo público."""
    texto = json.dumps(no.get("texto_publicavel") or no.get("texto") or "", ensure_ascii=False)
    m = _PADROES_SEGREDOS.search(texto)
    if m:
        return {"veredicto": "nao_publicar",
                "detalhe": f"padrão de segredo detetado: {m.group(0)[:20]}…",
                "dono": "gate_milk.filtro_segredos"}
    return {"veredicto": "ok", "detalhe": "sem padrões de credencial no texto público", "dono": "gate_milk.filtro_segredos"}


def _g5_epistemologia(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G5: o nó declara o seu estado epistémico e a sua cadeia de evidência E0-E3."""
    epist = no.get("estado_epistemico")
    cadeia = no.get("cadeia_evidencia")
    if epist not in _ESTADOS_EPISTEMICOS:
        return {"veredicto": "revisao_humana",
                "detalhe": f"estado epistémico ausente/inválido: {epist!r}",
                "dono": "no.estado_epistemico"}
    if cadeia not in ("E0", "E1", "E2", "E3"):
        if epist in ("facto_fonte", "leitura_situada", "consenso_local"):
            return {"veredicto": "revisao_humana",
                    "detalhe": f"cadeia de evidência ausente ({cadeia!r}) para estado exigente: {epist}",
                    "dono": "no.cadeia_evidencia"}
    if no.get("silencio"):
        return {"veredicto": "revisao_humana",
                "detalhe": "campo silêncio soberano ativo: SILENCE ≠ consentimento ≠ recusa ≠ ausência",
                "dono": "no.silencio"}
    return {"veredicto": "ok", "detalhe": f"epistémico: {epist}; evidência: {cadeia}", "dono": "no.estado_epistemico"}


def _g6_anti_folclorizacao(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G6: o património não é pitoresco; é vivo, situado e disputado."""
    texto = no.get("texto_publicavel") or no.get("texto") or ""
    m = _PADROES_FOLCLORIZACAO.search(texto)
    if m:
        return {"veredicto": "revisao_humana",
                "detalhe": f"padrão de folclorização detetado: {m.group(0)!r} — reescrever com quem vive o território",
                "dono": "gate_milk.regra_G6"}
    return {"veredicto": "ok", "detalhe": "sem padrão de folclorização", "dono": "gate_milk.regra_G6"}


def _g7_interoperabilidade(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G7: o nó vive no schema do grafo (engine/schema_version)."""
    schema = no.get("schema_version") or (leitura or {}).get("schema_version")
    if not schema:
        # o grafo canónico declara schema_version ao nível do documento;
        # um nó sem schema próprio herda-o — aceitável, mas registado.
        return {"veredicto": "ok", "detalhe": "herda schema_version do grafo", "dono": "grafo.schema_version"}
    return {"veredicto": "ok", "detalhe": f"schema_version: {schema}", "dono": "no.schema_version"}


def _g8_acessibilidade(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G8: o que é público tem texto legível (não só metadados)."""
    texto = (no.get("texto_publicavel") or no.get("texto") or "").strip()
    if len(texto) >= 15:  # mesmo mínimo de palavra_mundo do canal aberto
        return {"veredicto": "ok", "detalhe": f"texto público legível ({len(texto)} chars)", "dono": "no.texto_publicavel"}
    return {"veredicto": "revisao_humana",
            "detalhe": "sem texto público legível (mínimo 15 chars)",
            "dono": "no.texto_publicavel"}


def _g9_publicabilidade(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G9: o gate de publicação do milk_neural (9 critérios, explicável)."""
    if not NEURAL_DISPONIVEL:
        return {"veredicto": "indisponivel", "detalhe": "milk_neural não importável", "dono": "milk_neural.avaliar_gate_publicacao"}
    try:
        gate = avaliar_gate_publicacao(no)
    except Exception as exc:
        return {"veredicto": "indisponivel", "detalhe": f"erro: {exc}", "dono": "milk_neural.avaliar_gate_publicacao"}
    if gate.get("aprovado"):
        return {"veredicto": "ok", "detalhe": "gate de publicação: aprovado", "dono": "milk_neural.avaliar_gate_publicacao"}
    return {"veredicto": "nao_publicar",
            "detalhe": f"gate de publicação bloqueado: {gate.get('bloqueios', [])}",
            "dono": "milk_neural.avaliar_gate_publicacao"}


def _g10_validacao_humana(no: Dict[str, Any], leitura: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """G10: a decisão soberana é humana. A IA nunca decide publicação."""
    val = no.get("validacao_humana") or {}
    estado = no.get("estado_validacao") or no.get("estado") or ""
    if val.get("decisao") in ("aprovado", "publicar") or estado in ("publicavel", "dossie"):
        return {"veredicto": "ok",
                "detalhe": f"validação humana presente (revisor: {val.get('revisor', 'não registado')})",
                "dono": "validar_no_humano"}
    return {"veredicto": "revisao_humana",
            "detalhe": "aguarda validação humana soberana — a IA é assistiva, nunca decisória (R-G1)",
            "dono": "validar_no_humano"}


_AVALIADORES = {
    "G0": _g0_integridade_fonte,
    "G1": _g1_classificacao_acesso,
    "G2": _g2_dados_pessoais,
    "G3": _g3_direitos_licencas,
    "G4": _g4_seguranca,
    "G5": _g5_epistemologia,
    "G6": _g6_anti_folclorizacao,
    "G7": _g7_interoperabilidade,
    "G8": _g8_acessibilidade,
    "G9": _g9_publicabilidade,
    "G10": _g10_validacao_humana,
}

# Ordem de severidade para compor o veredicto final (o mais exigente prevalece)
_SEVERIDADE = {
    "ok": 0,
    "publicar": 1,
    "indisponivel": 2,          # precaução: falta de instrumento ≠ aprovação
    "precisa_consentimento": 3,
    "precisa_anonimizacao": 3,
    "revisao_humana": 4,
    "nao_publicar": 5,
}


def avaliar_gate_milk(no: Dict[str, Any],
                      leitura: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Porta única gate_milk: avalia um nó do grafo contra G0-G10 e devolve
    um veredicto explicável. Nada aqui publica, apaga ou altera — só lê e aconselha.
    """
    avaliacoes = {}
    for g, funcao in _AVALIADORES.items():
        try:
            avaliacoes[g] = funcao(no, leitura)
        except Exception as exc:  # cada falha vira revisao_humana, nunca aprovação
            avaliacoes[g] = {"veredicto": "indisponivel", "detalhe": f"erro: {exc}", "dono": funcao.__name__}

    niveis = {g: a["veredicto"] for g, a in avaliacoes.items()}
    pior = max(niveis.values(), key=lambda v: _SEVERIDADE.get(v, 4))

    if pior == "ok":
        veredicto_final = "publicar"          # só com G10 humano ok (o próprio G10 exige)
    elif pior == "nao_publicar":
        veredicto_final = "nao_publicar"
    elif pior in ("precisa_consentimento", "precisa_anonimizacao"):
        veredicto_final = pior
    elif pior == "indisponivel":
        veredicto_final = "revisao_humana"    # precaução
    else:
        veredicto_final = "revisao_humana"

    return {
        "gate": "gate_milk (unificado G0-G10)",
        "avaliado_em": _agora(),
        "no_id": no.get("id") or no.get("no_id"),
        "veredicto": veredicto_final,
        "veredictos_possiveis": list(VEREDICTOS),
        "gates_bloqueantes": sorted(g for g, v in niveis.items() if v not in ("ok",)),
        "avaliacoes": {g: {"veredicto": a["veredicto"],
                           "gate": f"{g} — {GATE_MILK_DESCRICOES[g]}",
                           "dono_executavel": a["dono"],
                           "detalhe": a["detalhe"]} for g, a in avaliacoes.items()},
        "nota": "IA assistiva, nunca decisória (R-G1). O veredicto é recomendação explicável; "
                "a decisão soberana é humana (G10).",
    }


# ---------------------------------------------------------------------------
# CLI — um comando, só o necessário (protocolo neurodivergente)
# ---------------------------------------------------------------------------
def _cli() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    no_id = sys.argv[1]
    caminho = Path("grafo_milk.json")
    if not caminho.exists():
        for extra in sys.argv[2:]:
            c = Path(extra)
            if c.exists():
                caminho = c
                break
    if not caminho.exists():
        print(f"[gate_milk] grafo não encontrado: {caminho.resolve()}")
        return 1
    grafo = json.loads(caminho.read_text(encoding="utf-8"))
    nos = grafo.get("nos", grafo)
    no = nos.get(no_id) if isinstance(nos, dict) else None
    if no is None:
        # v2: procurar também nas lojas do browser (entradas públicas + cofre suíço)
        no = _procurar_no_browser(no_id)
    if no is None:
        print(f"[gate_milk] nó não encontrado: {no_id}")
        return 1
    resultado = avaliar_gate_milk(no)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())