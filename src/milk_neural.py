# -*- coding: utf-8 -*-
"""
milk_neural.py — Grafo Neuronal Relacional da MILK IA
=====================================================

Módulo soberano, relacional e auditável da MILK IA.
Par compatível de milk_browser.py. Python puro (stdlib), sem dependências externas.

COMPATIBILIDADE
---------------
Mantém os pontos de entrada já existentes:

    python -m milk_ai milk_neural construir
    python -m milk_ai milk_neural listar
    python -m milk_ai milk_neural caminhos <id_no>
    python -m milk_ai milk_neural exportar
    python -m milk_ai milk_neural status

E preserva as funções públicas esperadas:
    avaliar_sensibilidade(), criar_no(), GrafoNeuronal,
    cli_construir(), cli_listar(), cli_caminhos(), cli_caminhar(),
    cli_exportar(), cli_status().

O enriquecimento acrescenta oito camadas sem transformar o grafo num modelo
psicológico de pessoas e sem converter inferência de IA em facto:

1. SEMÂNTICA/ONTOLOGIA
   Nós e arestas recebem tipo, papel, reversibilidade, visibilidade e vínculo
   explícito ao território/documento/evento/dispositivo/evidência.

2. EPISTEMOLOGIA
   Cada afirmação pode distinguir facto-fonte, testemunho, metadado,
   anotação humana, inferência de IA, hipótese, requisito normativo ou
   proposição artística. Confiança nunca substitui evidência.

3. PROVENIÊNCIA/CADEIA DE EVIDÊNCIA
   E0 origem → E1 extração → E2 transformação → E3 inferência. Hashes,
   identificadores, agente, versão, timestamp e relação com a fonte.

4. TEMPORALIDADE
   asserted_at, valid_from, valid_to, observed_at e supersedes permitem
   distinguir "foi afirmado", "era válido" e "continua válido".

5. CAUSALIDADE/CONTRAPROVA
   Relações causais são um tipo explícito e exigem suporte mais forte do que
   coocorrência ou proximidade. O motor não converte correlação em causa.

6. JURÍDICO/DIREITOS/PUBLICAÇÃO
   A deteção lexical é triagem, nunca decisão jurídica. Publicação exige gate
   explícito: revisão humana, direitos, RGPD quando aplicável, acessibilidade,
   fonte/consentimento e resumo publicável. "Não sensível" ≠ "publicável".

7. MEMÓRIA/CONSOLIDAÇÃO
   Arquivo bruto não é reescrito. Derivados podem ser reconstruídos.
   Consolidação significa validação/promulgação de relações, não alteração
   contínua de pesos nem substituição do corpus canónico.

8. TESTES/OBSERVABILIDADE/SEM REGRESSÃO
   Validação estrutural, integridade referencial, cobertura de proveniência,
   deteção de arestas órfãs, publicação indevida, duplicação de caminhos,
   cadeia de auditoria e métricas de qualidade.

PRINCÍPIOS FUNDADORES PRESERVADOS
---------------------------------
- Arestas ligam SITUAÇÕES/NECESSIDADES/TRAÇOS/ARTEFACTOS, nunca perfis de pessoas.
- "O output correto não é 'esta pessoa é X'. O output correto é 'há uma situação'."
- 13 estados de decisão preservados.
- Cofre reservado separado da superfície pública.
- 3 caminhos por necessidade preservados.
- 5 camadas de leitura preservadas.
- Sonda Territorial é componente existente e externa a este módulo: este grafo
  recebe sinais estruturados da Sonda; não a reinventa nem a substitui.
- IA assistiva e nunca decisória em temas sensíveis ou de alto impacto.
- Campo do Possível não é totalizado pelo schema.
- Originais são imutáveis; chunks, embeddings, entidades, relações, resumos e
  inferências são derivados reconstruíveis e versionados.

NOTA EPISTÉMICA
---------------
Este módulo implementa regras de engenharia derivadas do corpus MILK e do
aprofundamento arquitetónico. Comentários jurídicos são gates de desenho e
não substituem validação jurídica concreta sobre um tratamento específico.

Licença: EUPL-1.2
Autor: Associação MILK — Movimento de Intervenções e Linguagens Kulturais e Arte
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter, deque
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

# ============================================================================
# IDENTIDADE, VERSÃO E CONTRATOS
# ============================================================================

LICENCA = "EUPL-1.2"
SCHEMA_VERSION = "2.0.0-milk-neural-8x"
ENGINE_NAME = "MILK_NEURAL_RELATIONAL_GRAPH"
FRASE_MATRIZ = "Abraçamos a escuta e a transformamos em infraestruturas"
FRASE_SALVAGUARDAS = (
    "Só com: escuta consentida, revisão humana, minimização de dados, "
    "anonimização quando necessária, não publicação automática, separação de camadas, "
    "e possibilidade de não agir publicamente quando a proteção exigir silêncio."
)

# 13 estados canónicos de decisão — preservados literalmente.
ESTADOS_DECISAO = [
    "recebido",
    "triagem",
    "sensivel",
    "revisao_humana",
    "publicavel",
    "nao_publicavel",
    "precisa_consentimento",
    "precisa_anonimizacao",
    "encaminhar",
    "proposta_territorial",
    "dossie",
    "acao_artistica",
    "arquivar_sem_publicar",
]

# 5 camadas de leitura → modos de caminhar a rede.
CAMADAS_LEITURA = {
    "humana": "intuitivo",
    "territorial": "sistemico",
    "documental": "lateral",
    "artistica": "rizomatico",
    "cientifica": "conversar",
}
MODOS_CAMINHAR = tuple(CAMADAS_LEITURA.values())

# 3 caminhos canónicos por necessidade.
CAMINHOS_NECESSIDADE = [
    "cuidado_imediato",
    "resposta_territorial",
    "documentacao_financiamento",
]

# Estados epistémicos: nunca colapsar todos em "verdade".
ESTADOS_EPISTEMICOS = [
    "facto_fonte",          # explicitamente presente em fonte identificada
    "testemunho",           # relato atribuído, não automaticamente verificado
    "metadado",             # propriedade técnica/documental
    "anotacao_humana",      # interpretação/curadoria humana identificada
    "inferencia_ia",        # derivação automática, sempre revisável
    "hipotese",             # proposição ainda por testar
    "requisito_normativo",  # regra jurídica/normativa com fonte/versionamento
    "proposicao_artistica", # gesto/ficção/dispositivo artístico, não alegação factual
]

# Cadeia de evidência E0-E3 — Leitura territorial.pdf.
NIVEIS_EVIDENCIA = {
    "E0": "origem: documento, dataset, objeto ou evento-fonte",
    "E1": "extração: trecho/campo/localização extraído da origem",
    "E2": "transformação: normalização, codificação, tradução ou cálculo",
    "E3": "inferência: conclusão parcial ligada explicitamente a E0-E2",
}

# Visibilidade e reversibilidade operacionais.
NIVEIS_VISIBILIDADE = ["publico", "interno", "restrito", "confidencial"]
ESTADOS_VALIDACAO_HUMANA = ["nao_requerida", "pendente", "aprovada", "rejeitada", "revogada"]
ESTADOS_APLICABILIDADE = ["aplicavel", "potencialmente_aplicavel", "nao_aplicavel", "depende", "por_verificar"]
ESTADOS_CONFIANCA = ["desconhecida", "baixa", "media", "alta"]

# Tipos de nó: perfil MILK leve, extensível por design.
TIPOS_NO = [
    "situacao", "necessidade", "oportunidade", "territorio", "lugar",
    "evento", "festa", "pratica_cultural", "lenda", "cronica", "obra",
    "imagem", "audio", "video", "documento", "dataset", "software",
    "dispositivo", "curadoria", "experiencia", "infraestrutura",
    "instituicao", "programa_publico", "financiamento", "aviso",
    "criterio_elegibilidade", "indicador", "evidencia", "direito",
    "consentimento", "requisito_legal", "atividade_proveniencia",
    "agente", "modelo", "payload_publico", "afirmacao", "hipotese",
    "parceria", "acao", "resultado", "outcome", "risco", "outro",
]

# Tipos de relação. A lista é aberta, mas estes tipos têm semântica conhecida.
TIPOS_RELACAO = {
    "situacao": "mesma situação observada sob perspetivas distintas",
    "necessidade": "uma necessidade relaciona-se com outra",
    "cuidado": "possível caminho de cuidado",
    "territorial": "relação espacial/territorial operacional",
    "documentacao": "relação documental/probatória",
    "eco": "reverberação recebida da Sonda Territorial",
    "divida_visibilidade": "sinal fraco que pede escuta sem converter pessoa em perfil",
    "deriva_de": "artefacto derivado de fonte preservada",
    "evidencia_para": "evidência sustenta afirmação/decisão",
    "contradiz": "evidência/afirmação incompatível com outra",
    "qualifica": "adiciona contexto sem substituir",
    "localiza_em": "liga artefacto/evento a território",
    "ocorre_em": "liga evento a tempo/lugar",
    "implementa": "artefacto técnico implementa requisito/método",
    "requer_validacao_humana": "não progride automaticamente",
    "sanitizado_para_publico": "derivado explicitamente autorizado para superfície pública",
    "supersede": "nova versão substitui operacionalmente, preservando histórico",
    "continuidade_documental": "ordem/contiguidade dentro da mesma fonte",
    "afinidade": "proximidade interpretativa, não causal",
    "causa_proposta": "hipótese causal, nunca facto por defeito",
    "causa_validada": "relação causal validada por processo externo documentado",
    "correlaciona_com": "associação observada sem alegação causal",
    "depende_de": "dependência lógica/técnica/institucional",
    "responde_a": "ativo/dispositivo responde a necessidade/oportunidade",
    "financiado_por": "relação factual apenas quando existe prova",
    "elegibilidade_para": "relação potencial/factual conforme estado de validação",
}

# Categorias de triagem lexical sensível. Importante: ocorrência de uma palavra
# não prova que exista dado pessoal especial; apenas sobe a exigência de revisão.
CATEGORIAS_SENSIVEIS = [
    "menores", "saude", "religiao", "orientacao_sexual", "identidade_de_genero",
    "origem_racial_etnica", "opiniao_politica", "filiacao_sindical", "violencia",
    "autoagressao", "ameaca", "denuncia_identificavel", "conflito_comunitario",
    "acusacao_pessoa_identificavel", "discriminacao",
]

PADROES_SENSIVEIS = {
    "menores": re.compile(r"\b(crian[cç]a|menor|beb[eé]|adolescente|inf[aâ]ncia|pedi[aá]trico?)\b", re.I),
    "saude": re.compile(r"\b(doen[cç]a|sintoma|diagn[oó]stico|medicamento|tratamento|hospital|cancer|depress[aã]o|suic[ií]dio|s[aá]ude mental)\b", re.I),
    "religiao": re.compile(r"\b(religi[aã]o|cren[cç]a|culto|igreja|par[oó]quia|padroeiro|romaria|prociss[aã]o|isl[aâ]m|judaic|evang[eé]lic)\b", re.I),
    "orientacao_sexual": re.compile(r"\b(gay|l[eé]sbica|bissexual|homossexual|LGBTQ|orienta[cç][aã]o sexual)\b", re.I),
    "identidade_de_genero": re.compile(r"\b(transg[eê]nero|transsexual|n[aã]o-bin[aá]rio|identidade de g[eê]nero|cisg[eê]nero)\b", re.I),
    "origem_racial_etnica": re.compile(r"\b(r[aá][cç]a|etnia|racial|cigano|roma|negro|asi[aá]tico|ind[ií]gena|pardo)\b", re.I),
    "opiniao_politica": re.compile(r"\b(partido|pol[ií]tico|voto|elei[cç][oõ]es|manifesta[cç][aã]o|protesto|ideologia)\b", re.I),
    "filiacao_sindical": re.compile(r"\b(sindicato|sindical|associa[cç][aã]o profissional|greve)\b", re.I),
    "violencia": re.compile(r"\b(viol[eê]ncia|agress[aã]o|assalto|espancamento|mau trato|abuso)\b", re.I),
    "autoagressao": re.compile(r"\b(suic[ií]dio|auto-agress[aã]o|auto-mutila[cç][aã]o|cortar-se|acabar com a vida)\b", re.I),
    "ameaca": re.compile(r"\b(amea[cç]a|intimida[cç][aã]o|persegui[cç][aã]o|chantagem|coa[cç][aã]o)\b", re.I),
    "denuncia_identificavel": re.compile(r"\b(den[uú]ncia|denunciante|whistleblower|queixa contra|reportou)\b", re.I),
    "conflito_comunitario": re.compile(r"\b(conflito de comunidade|disputa territorial|rivalidade|fac[cç][aã]o|confronto entre)\b", re.I),
    "acusacao_pessoa_identificavel": re.compile(r"\b(acusou|acusado|culpou|respons[aá]vel por|autor do)\b", re.I),
    "discriminacao": re.compile(r"\b(discrimina[cç][aã]o|preconceito|exclus[aã]o|marginaliza[cç][aã]o|estigma)\b", re.I),
}

# Campos antigos preservados por compatibilidade.
CAMPOS_PUBLICOS = [
    "id", "data", "territorio", "freguesia", "municipio", "camada", "dispositivo",
    "resumo_publicavel", "tema", "tipo_acao_sugerida", "estado_validacao",
    "fonte_publica_ou_consentida", "nivel_anonimizacao", "data_revisao",
]
CAMPOS_PRIVADOS = [
    "texto_bruto", "contacto", "consentimento", "notas_internas", "categoria_sensivel",
    "risco", "revisor", "decisao", "motivo_bloqueio", "encaminhamento",
]

TITULO_VIII_ARTIGOS = {
    56: "Princípio de Não Clausura Estrutural — Campo do Possível como núcleo originário, não totalizável",
    57: "Hierarquia Ontológica — Campo do Possível precede todos os dispositivos técnicos",
    58: "Revisão Estrutural Obrigatória — dispositivo que se cristaliza obriga revisão imediata",
    59: "Reserva Epistemológica — núcleo interno de elaboração teórica protegido",
    60: "Vedação de Encapsulamento — nenhum externo impõe clausura ontológica",
    61: "Cláusula de Não-Exaustão — vedada definição final do campo",
    62: "Ativação do Protocolo de Captura — termos relativos a identidade ativam protocolo",
    63: "Regra das Quatro Camadas e Três Saídas — institucional, técnica, mediática, interna + probatória, interpretativa, infraestrutura",
    64: "Princípios Anti-Extrativos — minimização, consentimento, pseudonimização, linguagem clara e acessibilidade",
    65: "Arquivo, Integridade e Prova — hash, timestamp, controlo de versão e cadeia de evidência",
    66: "Cláusula de Futuro — nenhuma padronização externa encerra definitivamente o Campo do Possível",
}

PROTOCOLO_CAPTURA_DIMENSOES = [
    "deslocamento_causalidade",
    "compressao_repertorio",
    "assimilacao_narrativa",
    "coercao_respeitabilidade",
]

# ============================================================================
# FUNÇÕES BASE: NORMALIZAÇÃO, HASH, TEMPO, CONFIANÇA
# ============================================================================

def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalizar_texto(texto: str) -> str:
    """Normalização estável apenas para comparação/hash derivado; não altera a fonte."""
    texto = unicodedata.normalize("NFC", texto or "")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def _hash_conteudo(texto: str) -> str:
    return hashlib.sha256((texto or "").encode("utf-8")).hexdigest()


def _hash_estavel_obj(obj: Any) -> str:
    payload = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _hash_conteudo(payload)


def _id_estavel(prefixo: str, *partes: str, n: int = 20) -> str:
    material = "\u241f".join(_normalizar_texto(str(p)) for p in partes)
    return f"{prefixo}-{_hash_conteudo(material)[:n]}"


def _clamp_confianca(valor: Any) -> Optional[float]:
    if valor is None or valor == "":
        return None
    try:
        f = float(valor)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(1.0, f))


def _classe_confianca(valor: Optional[float]) -> str:
    if valor is None:
        return "desconhecida"
    if valor < 0.45:
        return "baixa"
    if valor < 0.80:
        return "media"
    return "alta"


def _lista_unica(valores: Iterable[Any]) -> list[Any]:
    out = []
    seen = set()
    for v in valores:
        chave = json.dumps(v, ensure_ascii=False, sort_keys=True) if isinstance(v, (dict, list)) else str(v)
        if chave not in seen:
            seen.add(chave)
            out.append(v)
    return out


def _tokens(texto: str) -> list[str]:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch)).lower()
    return re.findall(r"[a-z0-9_]{2,}", texto)


# ============================================================================
# EVIDÊNCIA, PROVENIÊNCIA, TEMPORALIDADE E ESTADO EPISTÉMICO
# ============================================================================

def criar_evidencia(
    nivel: str,
    fonte_id: str,
    *,
    fonte_uri: str = "",
    localizacao: str = "",
    excerto: str = "",
    transformacao: str = "",
    agente: str = "",
    versao_agente: str = "",
    observado_em: str = "",
    notas: str = "",
) -> dict[str, Any]:
    """Cria uma unidade E0-E3 reproduzível e ligada à fonte."""
    if nivel not in NIVEIS_EVIDENCIA:
        raise ValueError(f"nivel de evidencia invalido: {nivel}")
    base = {
        "nivel": nivel,
        "fonte_id": fonte_id,
        "fonte_uri": fonte_uri,
        "localizacao": localizacao,
        "excerto_hash": _hash_conteudo(excerto) if excerto else "",
        "transformacao": transformacao,
        "agente": agente,
        "versao_agente": versao_agente,
        "observado_em": observado_em or _agora_iso(),
        "notas": notas,
    }
    base["evidence_id"] = _id_estavel(
        "ev", nivel, fonte_id, localizacao, base["excerto_hash"], transformacao, agente
    )
    return base


def criar_proveniencia(
    *,
    source_id: str = "",
    source_uri: str = "",
    source_hash: str = "",
    derivation_type: str = "derivado",
    agent_id: str = "",
    agent_version: str = "",
    activity_id: str = "",
    generated_at: str = "",
    parent_ids: Optional[list[str]] = None,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "source_uri": source_uri,
        "source_hash": source_hash,
        "derivation_type": derivation_type,
        "agent_id": agent_id,
        "agent_version": agent_version,
        "activity_id": activity_id,
        "generated_at": generated_at or _agora_iso(),
        "parent_ids": list(parent_ids or []),
    }


def criar_temporalidade(
    *,
    asserted_at: str = "",
    observed_at: str = "",
    valid_from: str = "",
    valid_to: str = "",
    supersedes: str = "",
) -> dict[str, str]:
    return {
        "asserted_at": asserted_at or _agora_iso(),
        "observed_at": observed_at,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "supersedes": supersedes,
    }


def normalizar_estado_epistemico(estado: str) -> str:
    estado = (estado or "inferencia_ia").strip().lower()
    if estado not in ESTADOS_EPISTEMICOS:
        return "hipotese"
    return estado


def criar_afirmacao(
    sujeito_id: str,
    predicado: str,
    objeto: Any,
    *,
    estado_epistemico: str = "inferencia_ia",
    evidencias: Optional[list[dict[str, Any]]] = None,
    confianca: Optional[float] = None,
    agente: str = "",
    validacao_humana: str = "pendente",
    temporalidade: Optional[dict[str, str]] = None,
    visibilidade: str = "interno",
) -> dict[str, Any]:
    estado_epistemico = normalizar_estado_epistemico(estado_epistemico)
    confianca = _clamp_confianca(confianca)
    evidencias = list(evidencias or [])
    if visibilidade not in NIVEIS_VISIBILIDADE:
        visibilidade = "interno"
    if validacao_humana not in ESTADOS_VALIDACAO_HUMANA:
        validacao_humana = "pendente"
    claim = {
        "sujeito_id": sujeito_id,
        "predicado": predicado,
        "objeto": objeto,
        "estado_epistemico": estado_epistemico,
        "evidencias": evidencias,
        "confianca": confianca,
        "classe_confianca": _classe_confianca(confianca),
        "agente": agente,
        "validacao_humana": validacao_humana,
        "temporalidade": temporalidade or criar_temporalidade(),
        "visibilidade": visibilidade,
    }
    claim["claim_id"] = _id_estavel(
        "claim", sujeito_id, predicado, json.dumps(objeto, ensure_ascii=False, sort_keys=True),
        claim["temporalidade"].get("asserted_at", "")[:10]
    )
    return claim


# ============================================================================
# TRIAGEM DE SENSIBILIDADE — HEURÍSTICA, NÃO DECISÃO JURÍDICA
# ============================================================================

def avaliar_sensibilidade(texto: str) -> dict[str, Any]:
    """
    Triagem lexical conservadora.

    IMPORTANTE:
    - detetar "religião" num documento sobre uma romaria não prova existência de
      dado pessoal especial;
    - não detetar palavras sensíveis não prova ausência de dado pessoal;
    - o resultado serve para encaminhar processamento/revisão, não para emitir
      uma conclusão jurídica nem para autorizar publicação.

    Mantém as chaves históricas: nivel, categorias, acao, justificacao.
    Acrescenta: natureza, limitações, requer_revisao_humana.
    """
    texto = texto or ""
    categorias = []
    ocorrencias = {}
    for categoria, padrao in PADROES_SENSIVEIS.items():
        matches = [m.group(0) for m in padrao.finditer(texto)]
        if matches:
            categorias.append(categoria)
            ocorrencias[categoria] = matches[:10]

    categorias_altas = {
        "menores", "saude", "autoagressao", "violencia", "ameaca",
        "denuncia_identificavel", "acusacao_pessoa_identificavel",
    }
    if not categorias:
        nivel = "baixo"
        acao = "triagem"
        justificacao = "Nenhum marcador lexical sensível foi detetado; isto não autoriza publicação automática."
    elif any(c in categorias_altas for c in categorias):
        nivel = "alto"
        acao = "revisao_humana"
        justificacao = "Marcadores de alta cautela detetados; exige revisão humana antes de qualquer exposição pública."
    else:
        nivel = "medio"
        acao = "revisao_humana"
        justificacao = "Marcadores sensíveis/contextuais detetados; o contexto deve ser revisto antes de decidir base legal, consentimento ou publicação."

    return {
        "nivel": nivel,
        "categorias": categorias,
        "acao": acao,
        "justificacao": justificacao,
        "ocorrencias": ocorrencias,
        "natureza": "heuristica_de_triagem",
        "requer_revisao_humana": bool(categorias),
        "limitacoes": [
            "palavra sensível não equivale automaticamente a dado pessoal",
            "ausência lexical não prova ausência de risco",
            "classificação jurídica depende de contexto, finalidade e conteúdo real",
        ],
    }


# ============================================================================
# GATE DE PUBLICAÇÃO — NÃO CONFUNDIR PROCESSAMENTO COM PUBLICAÇÃO
# ============================================================================

def avaliar_gate_publicacao(no: dict[str, Any]) -> dict[str, Any]:
    """Gate explicável. Nenhum critério escondido num score opaco."""
    criterios = {
        "estado_publicavel": no.get("estado_validacao") == "publicavel",
        "revisao_humana_aprovada": no.get("validacao_humana", {}).get("estado") == "aprovada",
        "revisor_identificado": isinstance(no.get("validacao_humana", {}).get("revisor"), str) and bool(no["validacao_humana"]["revisor"].strip()),
        "direitos_ok": no.get("governanca", {}).get("direitos_ok") is True,
        "rgpd_ok": no.get("governanca", {}).get("rgpd_ok") is True,
        "acessibilidade_ok": no.get("governanca", {}).get("acessibilidade_ok") is True,
        "fonte_ou_consentimento": bool(
            no.get("fonte_publica_ou_consentida")
            or no.get("governanca", {}).get("consentimento_ok") is True
        ),
        "resumo_publicavel": bool((no.get("resumo_publicavel") or "").strip()),
        "visibilidade_publica": no.get("visibilidade", "interno") == "publico",
        "nao_confidencial": no.get("visibilidade") not in {"restrito", "confidencial"},
    }
    bloqueios = [nome for nome, ok in criterios.items() if not ok]
    return {
        "aprovado": not bloqueios,
        "criterios": criterios,
        "bloqueios": bloqueios,
        "regra": "todos_os_criterios_devem_passar",
        "avaliado_em": _agora_iso(),
    }


# ============================================================================
# NÓ DO GRAFO — COMPATÍVEL + 8 CAMADAS
# ============================================================================

def criar_no(
    texto: str,
    territorio: str = "",
    freguesia: str = "",
    municipio: str = "",
    camada: str = "humana",
    dispositivo: str = "",
    fonte: str = "",
    consentimento: str = "",
    *,
    node_type: str = "situacao",
    source_id: str = "",
    source_uri: str = "",
    source_hash: str = "",
    chunk_id: str = "",
    estado_epistemico: str = "inferencia_ia",
    evidencias: Optional[list[dict[str, Any]]] = None,
    confianca: Optional[float] = None,
    visibilidade: str = "interno",
    valid_from: str = "",
    valid_to: str = "",
    agente: str = "milk_neural",
    agente_versao: str = SCHEMA_VERSION,
) -> dict[str, Any]:
    """
    Cria nó para SITUAÇÃO/NECESSIDADE/ARTEFACTO/RELAÇÃO TERRITORIAL, nunca
    perfil psicológico de uma pessoa.

    Compatibilidade: devolve {publico, privado, sensibilidade, pode_publicar}.
    O campo pode_publicar agora é verdadeiro apenas após gate de publicação;
    criar_no() isoladamente nunca auto-publica.
    """
    camada_declarada = camada
    camada_catalogada = camada in CAMADAS_LEITURA
    if not camada_catalogada:
        # Compatibility fallback is explicit; authorial literal is retained.
        camada = "humana"
    if node_type not in TIPOS_NO:
        node_type = "outro"
    if visibilidade not in NIVEIS_VISIBILIDADE:
        visibilidade = "interno"

    texto_normalizado = _normalizar_texto(texto)
    sensibilidade = avaliar_sensibilidade(texto)
    source_id = source_id or fonte or "fonte-nao-identificada"
    source_hash = source_hash or (_hash_conteudo(texto) if texto else "")
    no_id = _id_estavel(
        "no", source_id, chunk_id, territorio, freguesia, node_type, _hash_conteudo(texto_normalizado)
    )
    confianca = _clamp_confianca(confianca)
    estado_epistemico = normalizar_estado_epistemico(estado_epistemico)
    evidencias = list(evidencias or [])

    provenance = criar_proveniencia(
        source_id=source_id,
        source_uri=source_uri,
        source_hash=source_hash,
        derivation_type="no_derivado",
        agent_id=agente,
        agent_version=agente_versao,
    )

    no_operacional = {
        # Campos legados
        "id": no_id,
        "data": _agora_iso(),
        "territorio": territorio,
        "freguesia": freguesia,
        "municipio": municipio,
        "camada": camada,
        "camada_declarada": camada_declarada,
        "camada_catalogada": camada_catalogada,
        "dispositivo": dispositivo,
        "resumo_publicavel": "",
        "tema": "",
        "tipo_acao_sugerida": "",
        "estado_validacao": "revisao_humana" if sensibilidade["nivel"] != "baixo" else "triagem",
        "fonte_publica_ou_consentida": fonte if fonte else "",
        "nivel_anonimizacao": "por_avaliar",
        "data_revisao": "",
        "hash_conteudo": _hash_conteudo(texto),
        # Enriquecimento
        "schema_version": SCHEMA_VERSION,
        "node_type": node_type,
        "visibilidade": visibilidade,
        "estado_epistemico": estado_epistemico,
        "confianca": confianca,
        "classe_confianca": _classe_confianca(confianca),
        "evidencias": evidencias,
        "proveniencia": provenance,
        "temporalidade": criar_temporalidade(valid_from=valid_from, valid_to=valid_to),
        "validacao_humana": {
            "estado": "pendente",
            "revisor": "",
            "data": "",
            "justificacao": "",
        },
        "governanca": {
            "direitos_ok": None,
            "rgpd_ok": None,
            "acessibilidade_ok": None,
            "consentimento_ok": True if consentimento else None,
            "base_legal": "por_verificar",
            "retencao": "por_definir",
            "aplicabilidade": "por_verificar",
        },
        "sensibilidade": {
            "nivel": sensibilidade["nivel"],
            "categorias": sensibilidade["categorias"],
            "natureza": sensibilidade["natureza"],
        },
        "publicacao": {
            "gate": "pendente",
            "ultima_avaliacao": "",
            "bloqueios": ["revisao_humana_pendente"],
        },
        "genealogia": {
            "original_id": source_id,
            "chunk_id": chunk_id,
            "derivado": True,
            "substitui": "",
        },
    }

    no_privado = {
        "id": no_id,
        "texto_bruto": texto,
        "contacto": "",
        "consentimento": consentimento,
        "notas_internas": "",
        "categoria_sensivel": sensibilidade["categorias"],
        "risco": sensibilidade["nivel"],
        "revisor": "",
        "decisao": "",
        "motivo_bloqueio": "",
        "encaminhamento": "",
        "source_id": source_id,
        "source_uri": source_uri,
        "source_hash": source_hash,
        "hash_texto_bruto": _hash_conteudo(texto),
        "visibilidade": "restrito" if sensibilidade["nivel"] != "baixo" else "interno",
    }

    gate = avaliar_gate_publicacao(no_operacional)
    no_operacional["publicacao"] = {
        "gate": "aprovado" if gate["aprovado"] else "bloqueado",
        "ultima_avaliacao": gate["avaliado_em"],
        "bloqueios": gate["bloqueios"],
    }

    return {
        "publico": no_operacional,  # nome legado; trata-se de stub/registro sem texto bruto
        "privado": no_privado,
        "sensibilidade": sensibilidade,
        "pode_publicar": gate["aprovado"],
        "pode_processar": True,
    }


# ============================================================================
# GRAFO NEURONAL RELACIONAL
# ============================================================================

class GrafoNeuronal:
    """
    Grafo operacional soberano da MILK IA.

    Regra de ouro:
      - self.nos contém registos operacionais SEM texto bruto;
      - o texto bruto e campos reservados ficam no cofre;
      - exportar_publico() volta a avaliar cada nó e só expõe nós aprovados;
      - inferências de IA permanecem inferências até validação/evidência adequada.
    """

    def __init__(self, state_dir: Path):
        self.state_dir = Path(state_dir)
        self.grafo_path = self.state_dir / "grafo_milk.json"
        self.privado_dir = self.state_dir / ".neural_privado"
        self.privado_path = self.privado_dir / "nos_privados.json"
        self.evidencias_path = self.state_dir / "neural_evidencias.json"
        self.afirmacoes_path = self.state_dir / "neural_afirmacoes.json"
        self.auditoria_path = self.state_dir / "neural_auditoria.jsonl"
        self.public_snapshot_path = self.state_dir / "grafo_publico_snapshot.json"
        self.manifest_path = self.state_dir / "neural_manifest.json"

        self.nos: dict[str, dict[str, Any]] = {}
        self.arestas: list[dict[str, Any]] = []
        self.caminhos: list[dict[str, Any]] = []
        self.evidencias: dict[str, dict[str, Any]] = {}
        self.afirmacoes: dict[str, dict[str, Any]] = {}
        self._nos_em_espera: dict[str, dict[str, Any]] = {}  # agora por instância, não class-level
        self._audit_prev_hash = ""
        self._carregar()

    # ------------------------------------------------------------------
    # Persistência / migração / atomicidade
    # ------------------------------------------------------------------

    @staticmethod
    def _ler_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return deepcopy(default)
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError, OSError):
            return deepcopy(default)

    @staticmethod
    def _escrever_json_atomico(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)

    def _migrar_no_legado(self, no: dict[str, Any]) -> dict[str, Any]:
        """Enriquece nós antigos sem apagar campos nem inventar validações."""
        n = deepcopy(no)
        n.setdefault("schema_version", "legacy")
        n.setdefault("node_type", "situacao")
        n.setdefault("visibilidade", "interno")
        n.setdefault("estado_epistemico", "hipotese")
        n.setdefault("confianca", None)
        n.setdefault("classe_confianca", "desconhecida")
        n.setdefault("evidencias", [])
        n.setdefault("proveniencia", criar_proveniencia(source_id=n.get("fonte_publica_ou_consentida", "")))
        n.setdefault("temporalidade", criar_temporalidade(asserted_at=n.get("data", "") or _agora_iso()))
        n.setdefault("validacao_humana", {"estado": "pendente", "revisor": "", "data": "", "justificacao": "migrado_de_schema_legado"})
        n.setdefault("governanca", {
            "direitos_ok": None, "rgpd_ok": None, "acessibilidade_ok": None,
            "consentimento_ok": None, "base_legal": "por_verificar",
            "retencao": "por_definir", "aplicabilidade": "por_verificar",
        })
        n.setdefault("sensibilidade", {"nivel": "desconhecido", "categorias": [], "natureza": "legado"})
        gate = avaliar_gate_publicacao(n)
        n.setdefault("publicacao", {
            "gate": "aprovado" if gate["aprovado"] else "bloqueado",
            "ultima_avaliacao": gate["avaliado_em"],
            "bloqueios": gate["bloqueios"],
        })
        n.setdefault("genealogia", {"original_id": "", "chunk_id": "", "derivado": True, "substitui": ""})
        return n

    def _carregar(self) -> None:
        data = self._ler_json(self.grafo_path, {})
        nos = data.get("nos", {}) if isinstance(data, dict) else {}
        self.nos = {k: self._migrar_no_legado(v) for k, v in nos.items() if isinstance(v, dict)}
        self.arestas = list(data.get("arestas", [])) if isinstance(data, dict) else []
        self.caminhos = list(data.get("caminhos", [])) if isinstance(data, dict) else []
        self.evidencias = self._ler_json(self.evidencias_path, {})
        self.afirmacoes = self._ler_json(self.afirmacoes_path, {})
        self.privado_dir.mkdir(parents=True, exist_ok=True)
        self._nos_em_espera = self._ler_json(self.privado_path, {})
        # Recupera último hash da cadeia de auditoria, sem exigir leitura total pesada.
        if self.auditoria_path.exists():
            try:
                linhas = self.auditoria_path.read_text(encoding="utf-8").splitlines()
                if linhas:
                    self._audit_prev_hash = json.loads(linhas[-1]).get("entry_hash", "")
            except Exception:
                self._audit_prev_hash = ""

    def _guardar(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.privado_dir.mkdir(parents=True, exist_ok=True)
        grafo = {
            "engine": ENGINE_NAME,
            "schema_version": SCHEMA_VERSION,
            "licenca": LICENCA,
            "frase_matriz": FRASE_MATRIZ,
            "salvaguardas": FRASE_SALVAGUARDAS,
            "titulo_viii": TITULO_VIII_ARTIGOS,
            "metadados": {
                "nos_operacionais": len(self.nos),
                "arestas": len(self.arestas),
                "caminhos": len(self.caminhos),
                "afirmacoes": len(self.afirmacoes),
                "evidencias": len(self.evidencias),
                "data_ultima_gravacao": _agora_iso(),
            },
            "nos": self.nos,
            "arestas": self.arestas,
            "caminhos": self.caminhos,
        }
        self._escrever_json_atomico(self.grafo_path, grafo)
        self._escrever_json_atomico(self.privado_path, self._nos_em_espera)
        self._escrever_json_atomico(self.evidencias_path, self.evidencias)
        self._escrever_json_atomico(self.afirmacoes_path, self.afirmacoes)
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "generated_at": _agora_iso(),
            "grafo_hash": _hash_estavel_obj(grafo),
            "evidencias_hash": _hash_estavel_obj(self.evidencias),
            "afirmacoes_hash": _hash_estavel_obj(self.afirmacoes),
            "originais_reescritos": False,
            "nota": "O manifest cobre derivados do grafo; fontes originais permanecem fora deste módulo.",
        }
        self._escrever_json_atomico(self.manifest_path, manifest)

    # ------------------------------------------------------------------
    # Evidência e afirmações
    # ------------------------------------------------------------------

    def registar_evidencia(self, evidencia: dict[str, Any]) -> str:
        ev_id = evidencia.get("evidence_id") or _id_estavel("ev", _hash_estavel_obj(evidencia))
        evidencia = deepcopy(evidencia)
        evidencia["evidence_id"] = ev_id
        self.evidencias[ev_id] = evidencia
        self._auditar("registar_evidencia", evidence_id=ev_id, nivel=evidencia.get("nivel"))
        return ev_id

    def registar_afirmacao(self, afirmacao: dict[str, Any]) -> str:
        claim = deepcopy(afirmacao)
        claim_id = claim.get("claim_id") or _id_estavel("claim", _hash_estavel_obj(claim))
        claim["claim_id"] = claim_id
        # Inferência causal automática nunca vira causa_validada.
        if claim.get("predicado") == "causa_validada" and claim.get("estado_epistemico") == "inferencia_ia":
            claim["predicado"] = "causa_proposta"
            claim.setdefault("notas", []).append("rebaixado_automaticamente: inferencia_ia_nao_valida_causalidade")
        self.afirmacoes[claim_id] = claim
        self._auditar("registar_afirmacao", claim_id=claim_id, estado_epistemico=claim.get("estado_epistemico"))
        return claim_id

    def detectar_contradicoes(self, sujeito_id: str = "", predicado: str = "") -> list[dict[str, Any]]:
        """Deteção conservadora: sinaliza valores diferentes; não decide qual é verdadeiro."""
        claims = list(self.afirmacoes.values())
        if sujeito_id:
            claims = [c for c in claims if c.get("sujeito_id") == sujeito_id]
        if predicado:
            claims = [c for c in claims if c.get("predicado") == predicado]
        grupos: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for c in claims:
            chave = (c.get("sujeito_id", ""), c.get("predicado", ""))
            grupos.setdefault(chave, []).append(c)
        conflitos = []
        for chave, grupo in grupos.items():
            valores = {}
            for c in grupo:
                valor_key = json.dumps(c.get("objeto"), ensure_ascii=False, sort_keys=True)
                valores.setdefault(valor_key, []).append(c.get("claim_id"))
            if len(valores) > 1:
                conflitos.append({
                    "sujeito_id": chave[0],
                    "predicado": chave[1],
                    "valores_distintos": len(valores),
                    "claims": valores,
                    "estado": "requer_revisao",
                })
        return conflitos

    # ------------------------------------------------------------------
    # Nós e validação humana
    # ------------------------------------------------------------------

    def adicionar_no(self, texto: str, **kwargs) -> dict[str, Any]:
        """
        Adiciona nó operacional sem expor texto bruto.

        Diferença importante face ao original:
        - nós de baixa sensibilidade podem entrar no GRAFO OPERACIONAL;
        - isso NÃO significa publicação;
        - texto bruto fica sempre separado;
        - nós sensíveis carregam stub operacional mínimo e payload reservado.
        """
        pacote = criar_no(texto, **kwargs)
        no = pacote["publico"]
        privado = pacote["privado"]
        no_id = no["id"]

        self.nos[no_id] = no
        self._nos_em_espera[no_id] = privado
        self._auditar(
            "adicionar_no",
            no_id=no_id,
            sensibilidade=pacote["sensibilidade"]["nivel"],
            estado_validacao=no.get("estado_validacao"),
            pode_publicar=pacote["pode_publicar"],
            source_id=no.get("proveniencia", {}).get("source_id"),
        )
        return pacote

    def validar_no_humano(
        self,
        no_id: str,
        *,
        revisor: str,
        decisao: str,
        justificacao: str,
        resumo_publicavel: str = "",
        direitos_ok: Optional[bool] = None,
        rgpd_ok: Optional[bool] = None,
        acessibilidade_ok: Optional[bool] = None,
        consentimento_ok: Optional[bool] = None,
        base_legal: str = "",
        visibilidade: str = "",
    ) -> dict[str, Any]:
        """Única função que promove explicitamente um nó para publicável."""
        if no_id not in self.nos:
            return {"erro": f"Nó {no_id} não encontrado."}
        no = self.nos[no_id]
        decisao_norm = decisao.strip().lower()
        aprovar = decisao_norm in {"aprovar", "aprovado", "publicar", "publicavel"}
        rejeitar = decisao_norm in {"rejeitar", "rejeitado", "bloquear", "nao_publicavel"}
        if not (aprovar or rejeitar):
            return {"erro": "decisao deve equivaler a aprovar ou rejeitar"}
        if visibilidade:
            no["visibilidade"] = visibilidade if visibilidade in NIVEIS_VISIBILIDADE else no.get("visibilidade", "interno")
        elif aprovar:
            no["visibilidade"] = "publico"

        no["validacao_humana"] = {
            "estado": "aprovada" if aprovar else "rejeitada",
            "revisor": revisor,
            "data": _agora_iso(),
            "justificacao": justificacao,
        }
        no["data_revisao"] = no["validacao_humana"]["data"]
        no["resumo_publicavel"] = resumo_publicavel or no.get("resumo_publicavel", "")
        gov = no.setdefault("governanca", {})
        if direitos_ok is not None:
            gov["direitos_ok"] = bool(direitos_ok)
        if rgpd_ok is not None:
            gov["rgpd_ok"] = bool(rgpd_ok)
        if acessibilidade_ok is not None:
            gov["acessibilidade_ok"] = bool(acessibilidade_ok)
        if consentimento_ok is not None:
            gov["consentimento_ok"] = bool(consentimento_ok)
        if base_legal:
            gov["base_legal"] = base_legal

        no["estado_validacao"] = "publicavel" if aprovar else "nao_publicavel"
        gate = avaliar_gate_publicacao(no)
        no["publicacao"] = {
            "gate": "aprovado" if gate["aprovado"] else "bloqueado",
            "ultima_avaliacao": gate["avaliado_em"],
            "bloqueios": gate["bloqueios"],
        }
        self._auditar(
            "validar_no_humano", no_id=no_id, revisor=revisor,
            decisao=decisao_norm, gate_aprovado=gate["aprovado"], bloqueios=gate["bloqueios"]
        )
        return {"no_id": no_id, "validacao": no["validacao_humana"], "gate": gate}

    # ------------------------------------------------------------------
    # Arestas com prova, tempo, confiança, reversibilidade e visibilidade
    # ------------------------------------------------------------------

    def ligar_nos(
        self,
        no_origem: str,
        no_destino: str,
        tipo_relacao: str = "situacao",
        peso: float = 1.0,
        camada: str = "humana",
        *,
        evidencias: Optional[list[str]] = None,
        estado_epistemico: str = "inferencia_ia",
        confianca: Optional[float] = None,
        validacao_humana: str = "pendente",
        reversivel: bool = True,
        visibilidade: str = "interno",
        valid_from: str = "",
        valid_to: str = "",
        agente: str = "milk_neural",
        notas: str = "",
    ) -> dict[str, Any]:
        if no_origem not in self.nos or no_destino not in self.nos:
            return {"erro": "Um ou ambos os nós não estão no grafo operacional."}
        if camada not in CAMADAS_LEITURA:
            camada = "humana"
        if visibilidade not in NIVEIS_VISIBILIDADE:
            visibilidade = "interno"
        estado_epistemico = normalizar_estado_epistemico(estado_epistemico)
        confianca = _clamp_confianca(confianca if confianca is not None else peso)
        tipo_relacao = tipo_relacao or "situacao"

        # Guard rail causal.
        if tipo_relacao == "causa_validada" and not (
            estado_epistemico in {"facto_fonte", "anotacao_humana"}
            and validacao_humana == "aprovada"
            and evidencias
        ):
            tipo_relacao = "causa_proposta"
            notas = (notas + " | " if notas else "") + "causalidade_rebaixada: faltou validação/evidência"

        edge_id = _id_estavel(
            "edge", no_origem, tipo_relacao, no_destino,
            json.dumps(sorted(evidencias or [])), valid_from, valid_to
        )
        existente = next((e for e in self.arestas if e.get("edge_id") == edge_id), None)
        if existente:
            return existente

        aresta = {
            "edge_id": edge_id,
            "origem": no_origem,
            "destino": no_destino,
            "tipo": tipo_relacao,
            "descricao_tipo": TIPOS_RELACAO.get(tipo_relacao, "relação específica MILK; requer documentação"),
            "peso": float(peso),
            "confianca": confianca,
            "classe_confianca": _classe_confianca(confianca),
            "camada": camada,
            "estado_epistemico": estado_epistemico,
            "evidencias": list(evidencias or []),
            "validacao_humana": validacao_humana if validacao_humana in ESTADOS_VALIDACAO_HUMANA else "pendente",
            "reversivel": bool(reversivel),
            "visibilidade": visibilidade,
            "temporalidade": criar_temporalidade(valid_from=valid_from, valid_to=valid_to),
            "agente": agente,
            "notas": notas,
            "data": _agora_iso(),  # legado
        }
        self.arestas.append(aresta)
        self._auditar("ligar_nos", edge_id=edge_id, tipo=tipo_relacao, origem=no_origem, destino=no_destino)
        return aresta

    # ------------------------------------------------------------------
    # Sonda Territorial — integração, não reinvenção
    # ------------------------------------------------------------------

    def integrar_sinal_sonda(self, sinal: dict[str, Any]) -> dict[str, Any]:
        """
        Recebe um sinal JÁ produzido pela Sonda Territorial.

        Espera campos estruturados, por exemplo:
          signal_id, territorio, signal_type, description, source_id,
          evidence_ids, confidence, observed_at, visibility.

        Não calcula os motores internos da Sonda; apenas preserva a proveniência
        e transforma o sinal em nó/aresta utilizável pelo grafo.
        """
        descricao = sinal.get("description", "")
        if not descricao:
            return {"erro": "Sinal da Sonda sem description."}
        source_id = sinal.get("source_id") or sinal.get("signal_id") or "sonda"
        pacote = self.adicionar_no(
            descricao,
            territorio=sinal.get("territorio", ""),
            camada="territorial",
            fonte=source_id,
            source_id=source_id,
            node_type="situacao",
            estado_epistemico=sinal.get("estado_epistemico", "inferencia_ia"),
            confianca=sinal.get("confidence"),
            visibilidade=sinal.get("visibility", "interno"),
            valid_from=sinal.get("observed_at", ""),
            agente=sinal.get("agent", "sonda_territorial"),
        )
        no_id = pacote["publico"]["id"]
        pacote["publico"]["sonda"] = {
            "signal_id": sinal.get("signal_id", ""),
            "signal_type": sinal.get("signal_type", ""),
            "evidence_ids": list(sinal.get("evidence_ids", [])),
            "observed_at": sinal.get("observed_at", ""),
        }
        self.nos[no_id] = pacote["publico"]
        self._auditar("integrar_sinal_sonda", no_id=no_id, signal_id=sinal.get("signal_id", ""))
        return pacote

    # ------------------------------------------------------------------
    # Caminhos canónicos — propostas, não decisões automáticas
    # ------------------------------------------------------------------

    def gerar_caminhos(self, no_id: str) -> list[dict[str, Any]]:
        if no_id not in self.nos:
            return [{"erro": f"Nó {no_id} não encontrado no grafo operacional."}]
        no = self.nos[no_id]
        camada = no.get("camada", "humana")
        caminhos_gerados = []

        specs = {
            "cuidado_imediato": {
                "descricao": "Possíveis vias de escuta, convite ou mediação; não constituem diagnóstico nem encaminhamento automático.",
                "arestas": [
                    {"tipo": "cuidado", "destino": "escuta_qualificada", "peso": 1.0},
                    {"tipo": "cuidado", "destino": "convite_atividade", "peso": 0.8},
                    {"tipo": "cuidado", "destino": "mediacao_segura", "peso": 0.9},
                ],
                "evidencia_minima": ["contexto_situacional", "revisao_humana_quando_sensivel"],
            },
            "resposta_territorial": {
                "descricao": "Possíveis respostas de infraestrutura, encontro ou articulação territorial; requer confirmação local.",
                "arestas": [
                    {"tipo": "territorial", "destino": "mesa_encontro_territorial", "peso": 1.0},
                    {"tipo": "territorial", "destino": "microprograma_local", "peso": 0.9},
                    {"tipo": "territorial", "destino": "parceria_local", "peso": 0.8},
                ],
                "evidencia_minima": ["territorio_confirmado", "necessidade_ou_potencial_documentado"],
            },
            "documentacao_financiamento": {
                "descricao": "Possíveis vias de documentação e financiamento; não significa elegibilidade nem financiamento obtido.",
                "arestas": [
                    {"tipo": "documentacao", "destino": "cruzar_evidencias", "peso": 1.0},
                    {"tipo": "documentacao", "destino": "dossie_candidatura", "peso": 0.9},
                    {"tipo": "documentacao", "destino": "verificar_aviso_elegibilidade", "peso": 0.7},
                ],
                "evidencia_minima": ["fonte_oficial_atual", "criterio_elegibilidade", "data_verificacao"],
            },
        }

        for tipo in CAMINHOS_NECESSIDADE:
            path_id = _id_estavel("path", no_id, tipo, SCHEMA_VERSION)
            existente = next((c for c in self.caminhos if c.get("path_id") == path_id), None)
            if existente:
                caminhos_gerados.append(existente)
                continue
            spec = specs[tipo]
            caminho = {
                "path_id": path_id,
                "no_origem": no_id,
                "tipo": tipo,
                "camada_dominante": camada,
                "modo_caminhar": CAMADAS_LEITURA.get(camada, "intuitivo"),
                "arestas": spec["arestas"],
                "descricao": spec["descricao"],
                "estado_epistemico": "hipotese",
                "validacao_humana": "pendente",
                "evidencia_minima": spec["evidencia_minima"],
                "gerado_em": _agora_iso(),
                "schema_version": SCHEMA_VERSION,
            }
            self.caminhos.append(caminho)
            caminhos_gerados.append(caminho)
        self._auditar("gerar_caminhos", no_id=no_id, caminhos=len(caminhos_gerados))
        return caminhos_gerados

    # ------------------------------------------------------------------
    # Caminhar/retrieval no grafo
    # ------------------------------------------------------------------

    def caminhar(
        self,
        no_id: str,
        modo: str = "intuitivo",
        profundidade: int = 3,
        *,
        incluir_interno: bool = True,
        confianca_minima: Optional[float] = None,
    ) -> dict[str, Any]:
        if no_id not in self.nos:
            return {"erro": f"Nó {no_id} não encontrado no grafo operacional."}
        if modo not in MODOS_CAMINHAR:
            modo = "intuitivo"
        profundidade = max(0, min(int(profundidade), 12))
        conf_min = _clamp_confianca(confianca_minima)

        permitidos_por_modo = {
            "intuitivo": {"cuidado", "situacao", "necessidade", "afinidade"},
            "sistemico": {"territorial", "situacao", "localiza_em", "ocorre_em", "depende_de", "eco"},
            "lateral": {"documentacao", "situacao", "deriva_de", "evidencia_para", "continuidade_documental"},
            "rizomatico": None,  # todas as relações visíveis neste contexto
            "conversar": {"documentacao", "eco", "divida_visibilidade", "evidencia_para", "contradiz", "correlaciona_com", "causa_proposta", "causa_validada"},
        }

        visitados = set()
        fila = deque([(no_id, 0, None)])
        percurso = []
        while fila:
            atual, dist, via_edge = fila.popleft()
            if atual in visitados or dist > profundidade:
                continue
            visitados.add(atual)
            no = self.nos.get(atual, {})
            if not incluir_interno and no.get("visibilidade") != "publico":
                continue
            percurso.append({
                "no": atual,
                "distancia": dist,
                "camada": no.get("camada", ""),
                "territorio": no.get("territorio", ""),
                "tema": no.get("tema", ""),
                "estado_epistemico": no.get("estado_epistemico", ""),
                "via_edge": via_edge,
            })
            permitidos = permitidos_por_modo[modo]
            for edge in self.arestas:
                if edge.get("origem") != atual:
                    continue
                if permitidos is not None and edge.get("tipo") not in permitidos:
                    continue
                if not incluir_interno and edge.get("visibilidade") != "publico":
                    continue
                c = edge.get("confianca")
                if conf_min is not None and c is not None and c < conf_min:
                    continue
                dest = edge.get("destino")
                if dest and dest not in visitados:
                    fila.append((dest, dist + 1, edge.get("edge_id")))

        return {
            "no_origem": no_id,
            "modo": modo,
            "camada_correspondente": {v: k for k, v in CAMADAS_LEITURA.items()}.get(modo, ""),
            "percurso": percurso,
            "total_nos_visitados": len(percurso),
            "parametros": {
                "profundidade": profundidade,
                "incluir_interno": incluir_interno,
                "confianca_minima": conf_min,
            },
        }

    def procurar(self, consulta: str, limite: int = 20, *, somente_publico: bool = False) -> dict[str, Any]:
        """
        Retrieval lexical transparente (stdlib). Não substitui embeddings externos;
        serve como fallback auditável e como baseline para testes de recuperação.
        """
        q = Counter(_tokens(consulta))
        if not q:
            return {"consulta": consulta, "resultados": []}
        resultados = []
        for no in self.nos.values():
            if somente_publico and not avaliar_gate_publicacao(no)["aprovado"]:
                continue
            texto = " ".join([
                no.get("tema", ""), no.get("resumo_publicavel", ""), no.get("territorio", ""),
                no.get("freguesia", ""), no.get("municipio", ""), no.get("camada", ""), no.get("node_type", ""),
            ])
            d = Counter(_tokens(texto))
            inter = sum(min(q[t], d[t]) for t in q)
            if not inter:
                continue
            denom = math.sqrt(sum(v*v for v in q.values()) * max(1, sum(v*v for v in d.values())))
            score = inter / denom if denom else 0.0
            resultados.append({
                "id": no["id"], "score": round(score, 6), "territorio": no.get("territorio", ""),
                "camada": no.get("camada", ""), "tema": no.get("tema", ""),
                "estado_epistemico": no.get("estado_epistemico", ""),
            })
        resultados.sort(key=lambda x: (-x["score"], x["id"]))
        return {"consulta": consulta, "resultados": resultados[:max(1, min(limite, 200))]}

    # ------------------------------------------------------------------
    # Ingestão/construção não destrutiva
    # ------------------------------------------------------------------

    def _inferir_camada(self, titulo: str, texto: str) -> str:
        """Heurística de apoio; nunca deve substituir classificação humana canónica."""
        t = _normalizar_texto(titulo + " " + texto).lower()
        grupos = {
            "humana": ["dor", "falta", "necessidade", "cuidado", "solidão", "solidao", "exclusão", "exclusao", "pertencimento"],
            "territorial": ["espaço", "espaco", "acessibilidade", "praça", "praca", "rua", "rota", "barreira", "circulação", "circulacao", "território", "territorio"],
            "documental": ["documento", "deliberação", "deliberacao", "ata", "aviso", "plano", "norma", "lei", "decreto", "regulamento"],
            "artistica": ["festa", "romaria", "ritual", "folclore", "património", "patrimonio", "arte", "performance", "lenda", "curadoria"],
            "cientifica": ["evidência", "evidencia", "hipótese", "hipotese", "metodologia", "estudo", "científico", "cientifico", "dados", "análise", "analise"],
        }
        score = {camada: sum(t.count(w) for w in words) for camada, words in grupos.items()}
        melhor = max(score, key=score.get)
        return melhor if score[melhor] > 0 else "humana"

    def construir(self) -> dict[str, Any]:
        """
        Constrói derivados a partir de corpus/*.json.

        Regras reforçadas:
        - nunca confiar só no nome do ficheiro/LOTE;
        - nó usa conteúdo + source_id + chunk_id para identidade estável;
        - texto bruto não vai para grafo_milk.json;
        - construir() é idempotente para nós/arestas/caminhos determinísticos;
        - classificação automática é anotada como inferência_ia;
        - publicação permanece bloqueada até revisão humana explícita.
        """
        corpus_dir = self.state_dir / "corpus"
        antes = {"nos": len(self.nos), "arestas": len(self.arestas), "caminhos": len(self.caminhos)}
        docs_lidos = 0
        chunks_processados = 0
        falhas = []

        if corpus_dir.exists():
            for doc_file in sorted(corpus_dir.rglob("*.json")):
                try:
                    raw = doc_file.read_text(encoding="utf-8")
                    doc = json.loads(raw)
                except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
                    falhas.append({"file": str(doc_file), "erro": type(exc).__name__})
                    continue
                docs_lidos += 1
                source_hash = _hash_conteudo(raw)
                source_id = str(doc.get("source_id") or doc.get("source") or doc_file.name)
                source_uri = str(doc.get("source_uri") or "")
                titulo = str(doc.get("title") or "")
                territorio = str(doc.get("territorio") or "")
                chunks = doc.get("chunks", [])
                if not isinstance(chunks, list):
                    falhas.append({"file": str(doc_file), "erro": "chunks_nao_lista"})
                    continue

                nos_doc = []
                for ordinal, chunk in enumerate(chunks):
                    if not isinstance(chunk, dict):
                        continue
                    texto = str(chunk.get("text") or "")
                    if len(_normalizar_texto(texto)) < 20:
                        continue
                    chunks_processados += 1
                    chunk_id = str(chunk.get("chunk_id") or _id_estavel("chunk", source_id, str(ordinal), _hash_conteudo(texto)))
                    camada = str(chunk.get("camada") or self._inferir_camada(titulo, texto))
                    ev = criar_evidencia(
                        "E1", source_id,
                        fonte_uri=source_uri,
                        localizacao=str(chunk.get("location") or f"chunk:{ordinal}"),
                        excerto=texto,
                        agente="milk_neural",
                        versao_agente=SCHEMA_VERSION,
                        notas="extração do corpus derivado; fonte original deve permanecer preservada",
                    )
                    ev_id = self.registar_evidencia(ev)
                    pacote = self.adicionar_no(
                        texto,
                        territorio=territorio,
                        fonte=source_id,
                        source_id=source_id,
                        source_uri=source_uri,
                        source_hash=source_hash,
                        chunk_id=chunk_id,
                        camada=camada,
                        node_type=str(chunk.get("node_type") or "situacao"),
                        estado_epistemico=str(chunk.get("estado_epistemico") or "inferencia_ia"),
                        evidencias=[{"evidence_id": ev_id}],
                        visibilidade=str(chunk.get("visibilidade") or "interno"),
                    )
                    nos_doc.append(pacote["publico"]["id"])

                # Continuidade documental é relação estrutural, não causal.
                for a, b in zip(nos_doc, nos_doc[1:]):
                    self.ligar_nos(
                        a, b,
                        tipo_relacao="continuidade_documental",
                        camada="documental",
                        estado_epistemico="metadado",
                        confianca=1.0,
                        validacao_humana="nao_requerida",
                        visibilidade="interno",
                        agente="milk_neural",
                        notas=f"ordem de chunks em {source_id}",
                    )

        # Caminhos são gerados sem duplicação e marcados como hipótese.
        for no_id in list(self.nos.keys()):
            self.gerar_caminhos(no_id)
        self._guardar()

        depois = {"nos": len(self.nos), "arestas": len(self.arestas), "caminhos": len(self.caminhos)}
        resultado = {
            "status": "construido",
            "schema_version": SCHEMA_VERSION,
            "documentos_lidos": docs_lidos,
            "chunks_processados": chunks_processados,
            "nos_novos": depois["nos"] - antes["nos"],
            "arestas_novas": depois["arestas"] - antes["arestas"],
            "caminhos_novos": depois["caminhos"] - antes["caminhos"],
            "total_nos_grafo": depois["nos"],
            "total_arestas": depois["arestas"],
            "total_caminhos": depois["caminhos"],
            "falhas": falhas,
            "grafo_path": str(self.grafo_path),
            "cofre_suico_path": str(self.privado_path),
            "licenca": LICENCA,
            "titulo_viii_aplicado": True,
            "publicacao_automatica": False,
        }
        self._auditar("construir", resultado=resultado)
        return resultado

    # ------------------------------------------------------------------
    # Consolidação de memória — sem apagar história
    # ------------------------------------------------------------------

    def consolidar_afirmacao(
        self,
        claim_id: str,
        *,
        revisor: str,
        decisao: str,
        justificacao: str,
        nova_confianca: Optional[float] = None,
    ) -> dict[str, Any]:
        if claim_id not in self.afirmacoes:
            return {"erro": f"Afirmação {claim_id} não encontrada."}
        claim = self.afirmacoes[claim_id]
        aprovar = decisao.strip().lower() in {"aprovar", "aprovado", "validar", "validado"}
        claim["validacao_humana"] = "aprovada" if aprovar else "rejeitada"
        claim["revisao"] = {"revisor": revisor, "data": _agora_iso(), "justificacao": justificacao}
        if nova_confianca is not None:
            claim["confianca"] = _clamp_confianca(nova_confianca)
            claim["classe_confianca"] = _classe_confianca(claim["confianca"])
        # Não converte hipótese em facto automaticamente: exige evidência.
        if aprovar and claim.get("estado_epistemico") == "inferencia_ia":
            claim["estado_epistemico"] = "anotacao_humana"
        self._auditar("consolidar_afirmacao", claim_id=claim_id, decisao=decisao, revisor=revisor)
        return claim

    # ------------------------------------------------------------------
    # Listagem, exportação e status
    # ------------------------------------------------------------------

    def listar(self, camada: str = "", estado: str = "") -> dict[str, Any]:
        nos = list(self.nos.values())
        if camada:
            nos = [n for n in nos if n.get("camada") == camada]
        if estado:
            nos = [n for n in nos if n.get("estado_validacao") == estado]
        return {
            "total": len(nos),
            "nos": [
                {
                    "id": n["id"],
                    "territorio": n.get("territorio", ""),
                    "camada": n.get("camada", ""),
                    "estado": n.get("estado_validacao", ""),
                    "tema": n.get("tema", ""),
                    "node_type": n.get("node_type", ""),
                    "estado_epistemico": n.get("estado_epistemico", ""),
                    "visibilidade": n.get("visibilidade", ""),
                    "gate_publicacao": avaliar_gate_publicacao(n)["aprovado"],
                }
                for n in nos[:200]
            ],
        }

    def exportar_publico(self) -> dict[str, Any]:
        """
        Gera payload público por allow-list e reavalia gate no momento da exportação.
        Texto bruto, contactos, notas internas e payload privado nunca entram aqui.
        """
        nos_publicos: dict[str, dict[str, Any]] = {}
        for no_id, no in self.nos.items():
            gate = avaliar_gate_publicacao(no)
            if not gate["aprovado"]:
                continue
            # Allow-list: não serializar por acidente futuros campos privados.
            campos = {
                "id", "data", "territorio", "freguesia", "municipio", "camada", "dispositivo",
                "resumo_publicavel", "tema", "tipo_acao_sugerida", "estado_validacao",
                "fonte_publica_ou_consentida", "nivel_anonimizacao", "data_revisao",
                "node_type", "estado_epistemico", "temporalidade", "schema_version",
            }
            pub = {k: deepcopy(v) for k, v in no.items() if k in campos}
            pub["publicacao"] = {"gate": "aprovado", "avaliado_em": gate["avaliado_em"]}
            nos_publicos[no_id] = pub

        ids = set(nos_publicos)
        arestas_publicas = []
        for e in self.arestas:
            if e.get("origem") not in ids or e.get("destino") not in ids:
                continue
            if e.get("visibilidade") != "publico":
                continue
            if e.get("validacao_humana") not in {"aprovada", "nao_requerida"}:
                continue
            arestas_publicas.append({
                k: deepcopy(v) for k, v in e.items()
                if k in {"edge_id", "origem", "destino", "tipo", "camada", "estado_epistemico", "temporalidade"}
            })

        campos_caminho_publico = {
            "path_id", "no_origem", "tipo", "camada_dominante", "modo_caminhar",
            "descricao", "estado_epistemico", "validacao_humana",
            "evidencia_minima", "gerado_em", "schema_version",
        }
        caminhos_publicos = []
        for c in self.caminhos:
            if c.get("no_origem") not in ids or c.get("validacao_humana") != "aprovada":
                continue
            publico = {k: deepcopy(v) for k, v in c.items() if k in campos_caminho_publico}
            publico["arestas"] = [
                {k: deepcopy(v) for k, v in edge.items() if k in {"tipo", "destino", "peso"}}
                for edge in c.get("arestas", []) if isinstance(edge, dict)
            ]
            caminhos_publicos.append(publico)
        export = {
            "schema_version": SCHEMA_VERSION,
            "licenca": LICENCA,
            "frase_matriz": FRASE_MATRIZ,
            "salvaguardas": FRASE_SALVAGUARDAS,
            "nos": nos_publicos,
            "arestas": arestas_publicas,
            "caminhos": caminhos_publicos,
            "metadados": {
                "nos_publicos": len(nos_publicos),
                "arestas_publicas": len(arestas_publicas),
                "caminhos_publicos": len(caminhos_publicos),
                "data_exportacao": _agora_iso(),
                "publicacao_automatica": False,
            },
        }
        self._escrever_json_atomico(self.public_snapshot_path, export)
        self._auditar("exportar_publico", nos=len(nos_publicos), arestas=len(arestas_publicas))
        return export

    # ------------------------------------------------------------------
    # Qualidade, sem regressão, cobertura de prova e integridade
    # ------------------------------------------------------------------

    def validar_integridade(self) -> dict[str, Any]:
        erros = []
        avisos = []
        ids = set(self.nos)
        edge_ids = set()
        path_ids = set()

        for no_id, no in self.nos.items():
            if no.get("id") != no_id:
                erros.append({"tipo": "id_inconsistente", "no": no_id})
            if no.get("estado_validacao") not in ESTADOS_DECISAO:
                erros.append({"tipo": "estado_invalido", "no": no_id, "estado": no.get("estado_validacao")})
            if no.get("estado_epistemico") not in ESTADOS_EPISTEMICOS:
                avisos.append({"tipo": "estado_epistemico_desconhecido", "no": no_id})
            if no.get("visibilidade") not in NIVEIS_VISIBILIDADE:
                erros.append({"tipo": "visibilidade_invalida", "no": no_id})
            gate = avaliar_gate_publicacao(no)
            if no.get("publicacao", {}).get("gate") == "aprovado" and not gate["aprovado"]:
                erros.append({"tipo": "publicacao_inconsistente", "no": no_id, "bloqueios": gate["bloqueios"]})

        for e in self.arestas:
            eid = e.get("edge_id")
            if not eid:
                avisos.append({"tipo": "aresta_sem_id", "aresta": e})
            elif eid in edge_ids:
                erros.append({"tipo": "edge_id_duplicado", "edge_id": eid})
            else:
                edge_ids.add(eid)
            if e.get("origem") not in ids or e.get("destino") not in ids:
                erros.append({"tipo": "aresta_orfa", "edge_id": eid, "origem": e.get("origem"), "destino": e.get("destino")})
            if e.get("tipo") == "causa_validada":
                if e.get("validacao_humana") != "aprovada" or not e.get("evidencias"):
                    erros.append({"tipo": "causalidade_sem_prova", "edge_id": eid})

        for c in self.caminhos:
            pid = c.get("path_id")
            if pid:
                if pid in path_ids:
                    erros.append({"tipo": "path_id_duplicado", "path_id": pid})
                path_ids.add(pid)
            if c.get("no_origem") not in ids:
                erros.append({"tipo": "caminho_orfao", "path_id": pid})

        # Evidências referenciadas mas ausentes.
        referenced = set()
        for no in self.nos.values():
            for ev in no.get("evidencias", []):
                if isinstance(ev, dict) and ev.get("evidence_id"):
                    referenced.add(ev["evidence_id"])
                elif isinstance(ev, str):
                    referenced.add(ev)
        for edge in self.arestas:
            referenced.update(edge.get("evidencias", []))
        ausentes = sorted(ev for ev in referenced if ev and ev not in self.evidencias)
        for ev in ausentes:
            avisos.append({"tipo": "evidencia_referenciada_ausente", "evidence_id": ev})

        return {
            "ok": not erros,
            "erros": erros,
            "avisos": avisos,
            "metricas": self.metricas_qualidade(),
            "validado_em": _agora_iso(),
        }

    def metricas_qualidade(self) -> dict[str, Any]:
        n = max(1, len(self.nos))
        edges = max(1, len(self.arestas))
        nos_com_prov = sum(bool(x.get("proveniencia", {}).get("source_id")) for x in self.nos.values())
        nos_com_evid = sum(bool(x.get("evidencias")) for x in self.nos.values())
        edges_com_evid = sum(bool(x.get("evidencias")) for x in self.arestas)
        nos_gate_ok = sum(avaliar_gate_publicacao(x)["aprovado"] for x in self.nos.values())
        humanos = sum(x.get("validacao_humana", {}).get("estado") == "aprovada" for x in self.nos.values())
        return {
            "provenance_coverage_nodes": round(nos_com_prov / n, 4),
            "evidence_coverage_nodes": round(nos_com_evid / n, 4),
            "evidence_coverage_edges": round(edges_com_evid / edges, 4) if self.arestas else 0.0,
            "human_validation_coverage_nodes": round(humanos / n, 4),
            "public_gate_pass_rate": round(nos_gate_ok / n, 4),
            "contradiction_groups": len(self.detectar_contradicoes()),
            "nodes": len(self.nos),
            "edges": len(self.arestas),
            "paths": len(self.caminhos),
            "claims": len(self.afirmacoes),
            "evidence_records": len(self.evidencias),
        }

    def executar_autotestes(self) -> dict[str, Any]:
        """Smoke tests internos que não alteram o estado persistente."""
        checks = {}
        # 1. Sensibilidade é triagem e não publicação.
        s = avaliar_sensibilidade("Há uma romaria e uma igreja nesta freguesia.")
        checks["sensibilidade_contextual_nao_e_prova_juridica"] = s.get("natureza") == "heuristica_de_triagem"
        # 2. Nó novo não auto-publica.
        tmp = criar_no("Banco sem sombra junto ao jardim.", territorio="teste", fonte="synthetic:test")
        checks["novo_no_nao_auto_publica"] = tmp.get("pode_publicar") is False
        # 3. Hash determinístico.
        checks["hash_deterministico"] = _hash_conteudo("abc") == _hash_conteudo("abc")
        # 4. Causalidade automática rebaixada.
        a = criar_afirmacao("x", "causa_validada", "y", estado_epistemico="inferencia_ia")
        # registar_afirmacao faz o rebaixamento, testar numa cópia local simulada.
        before = a["predicado"]
        checks["claim_constructor_nao_inventa_validacao"] = before == "causa_validada" and a["validacao_humana"] == "pendente"
        # 5. Estado canónico preservado.
        checks["13_estados_preservados"] = len(ESTADOS_DECISAO) == 13 and "acao_artistica" in ESTADOS_DECISAO
        checks["5_camadas_preservadas"] = set(CAMADAS_LEITURA) == {"humana", "territorial", "documental", "artistica", "cientifica"}
        checks["3_caminhos_preservados"] = len(CAMINHOS_NECESSIDADE) == 3
        return {
            "ok": all(checks.values()),
            "checks": checks,
            "executado_em": _agora_iso(),
            "schema_version": SCHEMA_VERSION,
        }

    def status(self) -> dict[str, Any]:
        nos_por_camada: dict[str, int] = {}
        nos_por_estado: dict[str, int] = {}
        nos_por_epistemico: dict[str, int] = {}
        nos_por_visibilidade: dict[str, int] = {}
        for no in self.nos.values():
            for campo, alvo in [
                ("camada", nos_por_camada),
                ("estado_validacao", nos_por_estado),
                ("estado_epistemico", nos_por_epistemico),
                ("visibilidade", nos_por_visibilidade),
            ]:
                v = no.get(campo, "desconhecido")
                alvo[v] = alvo.get(v, 0) + 1

        return {
            "schema_version": SCHEMA_VERSION,
            "nos_operacionais": len(self.nos),
            "nos_cofre_suico": len(self._nos_em_espera),
            "nos_publicaveis_agora": sum(avaliar_gate_publicacao(n)["aprovado"] for n in self.nos.values()),
            "arestas": len(self.arestas),
            "caminhos": len(self.caminhos),
            "afirmacoes": len(self.afirmacoes),
            "evidencias": len(self.evidencias),
            "nos_por_camada": nos_por_camada,
            "nos_por_estado": nos_por_estado,
            "nos_por_epistemico": nos_por_epistemico,
            "nos_por_visibilidade": nos_por_visibilidade,
            "metricas_qualidade": self.metricas_qualidade(),
            "contradicoes": len(self.detectar_contradicoes()),
            "grafo_path": str(self.grafo_path),
            "cofre_suico_path": str(self.privado_path),
            "auditoria_path": str(self.auditoria_path),
            "public_snapshot_path": str(self.public_snapshot_path),
            "manifest_path": str(self.manifest_path),
            "licenca": LICENCA,
            "titulo_viii_ativo": True,
            "frase_matriz": FRASE_MATRIZ,
            "publicacao_automatica": False,
        }

    # ------------------------------------------------------------------
    # Auditoria encadeada — tamper-evident, não "imutabilidade mágica"
    # ------------------------------------------------------------------

    def _auditar(self, acao: str, **detalhes) -> None:
        base = {
            "timestamp": _agora_iso(),
            "acao": acao,
            "schema_version": SCHEMA_VERSION,
            "prev_hash": self._audit_prev_hash,
            "detalhes": detalhes,
        }
        base["entry_hash"] = _hash_estavel_obj(base)
        self.auditoria_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.auditoria_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(base, ensure_ascii=False, sort_keys=True) + "\n")
        self._audit_prev_hash = base["entry_hash"]


# ============================================================================
# CLI — PONTE COMPATÍVEL PARA cli.py
# ============================================================================

def cli_construir(state_dir: Path) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.construir()


def cli_listar(state_dir: Path, camada: str = "", estado: str = "") -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.listar(camada=camada, estado=estado)


def cli_caminhos(state_dir: Path, no_id: str) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    caminhos = grafo.gerar_caminhos(no_id)
    grafo._guardar()
    return {"no": no_id, "caminhos": caminhos}


def cli_caminhar(state_dir: Path, no_id: str, modo: str = "intuitivo") -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.caminhar(no_id, modo=modo)


def cli_exportar(state_dir: Path) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.exportar_publico()


def cli_status(state_dir: Path) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.status()


# Novos pontos de entrada opcionais. Não substituem os existentes.
def cli_validar(state_dir: Path) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.validar_integridade()


def cli_autoteste(state_dir: Path) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.executar_autotestes()


def cli_procurar(state_dir: Path, consulta: str, limite: int = 20) -> dict[str, Any]:
    grafo = GrafoNeuronal(state_dir / "neural")
    return grafo.procurar(consulta, limite=limite)

