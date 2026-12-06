# FICHEIRO: milk_browser.py — guardar em C:\Users\Utilizador\MILK_AI_STATE_CANONICO\src (entrega 2026-09-21)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
milk_browser.py — Browser de Leitura Governada da MILK IA (reconstrução neural)

Módulo do milk_neural: lê entradas do território por 5 camadas, governa a sua
passagem por 13 estados de decisão, aplica o cofre suíço (público/privado) e
sincroniza apenas o que é publicável com o grafo neuronal relacional
(grafo_milk.json). IA assistiva, nunca decisória em temas sensíveis.

INTEGRAÇÃO milk_neural.py (2026-09-20, v2):
- PonteNeural liga o browser ao GrafoNeuronal REAL (classe GrafoNeuronal de
  milk_neural.py): adicionar_no(), ligar_nos(), validar_no_humano(),
  gerar_caminhos(), integrar_sinal_sonda(), detectar_contradicoes().
- Gate de sensibilidade unificado: o browser mantém as suas 13 categorias
  pt-PT e ACRESCENTA o veredicto de avaliar_sensibilidade() do milk_neural
  (15 categorias + natureza heurística + limitações). União, nunca substituição.
- Enriquecimento epistémico: cada entrada ganha estado_epistemico,
  cadeia de evidência E0-E3 e campos de silêncio (SILENCE ≠ consentimento,
  ≠ recusa, ≠ ausência, ≠ desconhecido).
- Fallback soberano: se milk_neural.py não estiver instalado, o browser
  continua a funcionar integralmente sozinho (sync legado grafo_milk.json).
- Regra de ouro do autor: só acrescentar, nunca retirar. Tudo o que
  existia na v1 permanece intacto.

Licença: EUPL-1.2
"""

from __future__ import annotations

import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Constantes de governação
# ---------------------------------------------------------------------------

ESTADOS_DECISAO = [
    "recebido",              # 1. entrada crua no browser
    "triagem",               # 2. leitura por camadas + gate de sensibilidade
    "sensivel",              # 3. categoria sensível detectada
    "revisao_humana",        # 4. humano soberano decide
    "publicavel",            # 5. validado para o grafo público
    "nao_publicavel",        # 6. fica no cofre, nunca no grafo
    "precisa_consentimento", # 7. aguarda consentimento explícito
    "precisa_anonimizacao",  # 8. pode publicar depois de anonimizar
    "encaminhar",            # 9. cuidado imediato (rede de apoio)
    "proposta_territorial",  # 10. resposta territorial
    "dossie",                # 11. documentação-financiamento
    "acao_artistica",        # 12. vira matéria de dispositivo MILK
    "arquivar_sem_publicar", # 13. arquivo interno
]

CAMADAS_LEITURA = [
    "humana",        # intuitivo — o que a pessoa sente e pede
    "territorial",   # sistêmico — que lugar, que freguesia, que festa
    "documental",    # lateral  — que fontes, provas, ligações documentais
    "artistica",     # rizomático — que forma estética pode tomar
    "cientifica",    # conversar — que evidência e método sustenta
]

MODO_CAMINHAR = {
    "humana": "intuitivo",
    "territorial": "sistemico",
    "documental": "lateral",
    "artistica": "rizomatico",
    "cientifica": "conversar",
}

# Núcleo de risco (sec. 5): gate ANTES de qualquer nó entrar no grafo público.
CATEGORIAS_SENSIVEIS = [
    "menores",
    "saude",
    "religiao",
    "orientacao_sexual",
    "identidade_genero",
    "origem_racial",
    "opiniao_politica",
    "violencia",
    "dados_pessoais",
    "situacao_migratoria",
    "deficiencia",
    "situacao_economica",
    "vida_privada",
]

# Heurística pt-PT por categoria (nível alto → revisao_humana obrigatória)
PADROES_SENSIVEIS: Dict[str, List[str]] = {
    "menores": [r"\bcrian[çc]as?\b", r"\bmenor(es)?\b", r"\bfilh[oa]s?\b", r"\bescola\b", r"\bcolegio\b"],
    "saude": [r"\bsa[úu]de\b", r"\bdoente\b", r"\bdoen[çc]a\b", r"\bmedicamento\b", r"\bhospital\b", r"\bdepress[ãa]o\b", r"\bsuic[íi]dio\b"],
    "religiao": [r"\breligi[ãa]o\b", r"\bpar[óo]quia\b", r"\bpadre\b", r"\bcren[çc]a\b"],
    "orientacao_sexual": [r"\bgay\b", r"\bl[ée]sbica\b", r"\bbissexual\b", r"\bhomossexual\b"],
    "identidade_genero": [r"\btrans\b", r"\bg[êe]nero\b", r"\btransexual\b", r"\bn[ãa]o[- ]bin[áa]ri[oa]\b"],
    "origem_racial": [r"\bra[çc]a\b", r"\bnegro\b", r"\bcigano\b", r"\bracista\b", r"\bxenofobia\b"],
    "opiniao_politica": [r"\bpartido\b", r"\bpol[íi]tica\b", r"\belei[çc][õo]es\b", r"\bgoverno\b"],
    "violencia": [r"\bviol[êe]ncia\b", r"\bagress[ãa]o\b", r"\bmaus[- ]tratos\b", r"\babuso\b"],
    "dados_pessoais": [r"\b\d{9}\b", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", r"\b9\d{8}\b"],
    "situacao_migratoria": [r"\bimigrante\b", r"\bmigrante\b", r"\basilo\b", r"\brefugiad[oa]\b"],
    "deficiencia": [r"\bdefici[êe]ncia\b", r"\bdeficiente\b", r"\bcadeira de rodas\b"],
    "situacao_economica": [r"\bdespejo\b", r"\bpobreza\b", r"\bsem[- ]abrigo\b", r"\bd[íi]vidas\b"],
    "vida_privada": [r"\bsegredo\b", r"\b[íi]ntimo\b", r"\bconfidencial\b"],
}

# Matriz de 3 caminhos por necessidade lida (mínimo de 3 arestas por necessidade)
CAMINHOS = {
    "cuidado_imediato": {
        "descricao": "Rede de apoio e encaminhamento humano. Prioridade máxima.",
        "estados": ["encaminhar"],
        "min_arestas": 3,
    },
    "resposta_territorial": {
        "descricao": "O lugar responde: junta, associação, artista, dispositivo MILK.",
        "estados": ["proposta_territorial", "acao_artistica"],
        "min_arestas": 3,
    },
    "documentacao_financiamento": {
        "descricao": "Vira dossiê, prova, candidatura, memória arquivada.",
        "estados": ["dossie", "arquivar_sem_publicar"],
        "min_arestas": 3,
    },
}

# Regras R-G1..R-G6 para a hipótese assistiva (Ollama local)
REGRAS_HIPOTESE = "\n".join([
    "R-G1: IA assistiva e nunca decisória em temas sensíveis.",
    "R-G2: o output correto não é 'esta pessoa é X', é 'há uma situação'.",
    "R-G3: arestas ligam SITUAÇÕES e NECESSIDADES, nunca pessoas.",
    "R-G4: campo público só recebe o que passou o gate e revisão.",
    "R-G5: toda a leitura declara a camada dominante e a confiança.",
    "R-G6: silêncio e ausência de dado também são leitura válida (vestígio).",
])

# Estados epistémicos do milk_neural (nunca colapsar tudo em "verdade")
ESTADOS_EPISTEMICOS = [
    "facto_fonte", "testemunho", "metadado", "anotacao_humana",
    "inferencia_ia", "hipotese", "requisito_normativo", "proposicao_artistica",
]

# Cadeia de evidência E0-E3 (Leitura territorial.pdf)
NIVEIS_EVIDENCIA = {
    "E0": "origem: entrada recebida pelo browser",
    "E1": "extração: trecho/campo lido da entrada",
    "E2": "transformação: leitura por camadas + gate",
    "E3": "inferência: hipótese/caminho proposto",
}


# ---------------------------------------------------------------------------
# PONTE PARA O GRAFO NEURONAL RELACIONAL (milk_neural.py)
# ---------------------------------------------------------------------------

try:
    import milk_neural as _mn
    _MILK_NEURAL_OK = True
except Exception:  # módulo ausente → fallback legado, nada se perde
    _mn = None
    _MILK_NEURAL_OK = False


class PonteNeural:
    """
    Ligação do browser ao GrafoNeuronal real de milk_neural.py.

    Princípios:
    - degradação graciosa: sem milk_neural, o browser funciona sozinho;
    - arestas ligam SITUAÇÕES/NECESSIDADES, nunca pessoas (R-G3);
    - a IA nunca promove um nó a publicável: só validar_no_humano() o faz;
    - o grafo neuronal usa o seu próprio cofre (.neural_privado).
    """

    def __init__(self, state_dir: Path | str):
        self.state_dir = Path(state_dir)
        self.disponivel = _MILK_NEURAL_OK
        self.grafo = None
        if self.disponivel:
            try:
                self.grafo = _mn.GrafoNeuronal(self.state_dir)
            except Exception:
                self.grafo = None
                self.disponivel = False

    def ingerir_no(self, texto: str, contexto: Dict[str, Any], leitura: Dict[str, Any],
                   id_entrada: str, estado: str) -> Dict[str, Any]:
        """Cria o nó-situação no grafo relacional + evidência E0."""
        if not self.disponivel or self.grafo is None:
            return {"integrado": False, "motivo": "milk_neural_indisponivel"}
        try:
            pacote = self.grafo.adicionar_no(
                texto,
                territorio=contexto.get("territorio", ""),
                freguesia=contexto.get("freguesia", ""),
                municipio=contexto.get("municipio", ""),
                camada=leitura["camada_dominante"],
                fonte=contexto.get("fonte", "milk_browser:" + id_entrada),
                consentimento=contexto.get("consentimento", ""),
                node_type="situacao",
                estado_epistemico="inferencia_ia",
                confianca=leitura.get("confianca", 0.4),
                visibilidade="interno",
            )
            no_id = pacote["publico"]["id"]
            try:
                ev = _mn.criar_evidencia(
                    "E0",
                    fonte_id=contexto.get("fonte", "milk_browser:" + id_entrada),
                    excerto=texto[:500],
                    transformacao="leitura por 5 camadas + gate de sensibilidade (milk_browser)",
                    agente="milk_browser",
                    versao_agente="v2-integrada",
                )
                self.grafo.registar_evidencia(ev)
            except Exception:
                pass
            return {"integrado": True, "no_id": no_id, "pode_publicar": pacote["pode_publicar"]}
        except Exception as e:
            return {"integrado": False, "motivo": f"erro: {e}"}

    def ligar_caminhos(self, no_id: str, leitura: Dict[str, Any], necessidade: str) -> Dict[str, Any]:
        """Matriz de 3 caminhos como arestas 'responde_a'/'afinidade' do grafo."""
        if not self.disponivel or self.grafo is None or not no_id:
            return {"ligado": False}
        ligacoes = []
        for caminho in CAMINHOS:
            # IDs do milk_neural são hashes estáveis: cache por caminho para
            # reutilizar o nó de necessidade canónico em vez de o recriar.
            destino = getattr(self, "_nos_necessidade", {}).get(caminho, "")
            if not destino or destino not in self.grafo.nos:
                try:
                    pac = self.grafo.adicionar_no(
                        "Necessidade canónica: " + caminho,
                        camada="territorial",
                        fonte="milk_browser:matriz_3_caminhos",
                        node_type="necessidade",
                        estado_epistemico="metadado",
                    )
                    destino = pac["publico"]["id"]
                    if not hasattr(self, "_nos_necessidade"):
                        self._nos_necessidade = {}
                    self._nos_necessidade[caminho] = destino
                except Exception:
                    continue
            try:
                self.grafo.ligar_nos(
                    no_id, destino,
                    tipo_relacao="responde_a" if caminho == necessidade else "afinidade",
                    peso=1.0 if caminho == necessidade else 0.4,
                    camada=leitura["camada_dominante"],
                    estado_epistemico="inferencia_ia",
                    confianca=leitura.get("confianca", 0.4),
                    notas="matriz 3 caminhos: " + caminho,
                )
                ligacoes.append(caminho)
            except Exception:
                continue
        try:
            self.grafo._guardar()
        except Exception:
            pass
        return {"ligado": True, "caminhos": ligacoes}

    def validar_humano(self, no_id: str, revisor: str, decisao: str, justificacao: str,
                       resumo_publico: str = "") -> Dict[str, Any]:
        """Revisão humana soberana propagada ao grafo neuronal."""
        if not self.disponivel or self.grafo is None or not no_id:
            return {"validado": False}
        try:
            r = self.grafo.validar_no_humano(
                no_id, revisor=revisor, decisao=decisao,
                justificacao=justificacao, resumo_publicavel=resumo_publico,
            )
            self.grafo._guardar()
            return {"validado": True, "resultado": r}
        except Exception as e:
            return {"validado": False, "erro": str(e)}

    def status(self) -> Dict[str, Any]:
        if not self.disponivel or self.grafo is None:
            return {"milk_neural": "indisponivel (fallback legado ativo)"}
        try:
            return {"milk_neural": "ativo", **self.grafo.status()}
        except Exception:
            return {"milk_neural": "ativo", "detalhe": "erro ao obter status"}

    def contradicoes(self) -> Any:
        if not self.disponivel or self.grafo is None:
            return []
        try:
            return self.grafo.detectar_contradicoes()
        except Exception:
            return []


# ---------------------------------------------------------------------------
# Núcleo do browser
# ---------------------------------------------------------------------------


class MilkBrowser:
    """Browser de leitura governada — porta de entrada da rede neural MILK."""

    def __init__(self, root: Path | str = "."):
        self.root = Path(root)
        self.priv_dir = self.root / ".browser_privado"
        self.priv_dir.mkdir(parents=True, exist_ok=True)
        self.pub_file = self.root / "browser_entradas_publicas.json"
        self.priv_file = self.priv_dir / "entradas_privadas.json"
        self.grafo_file = self.root / "grafo_milk.json"
        self.audit_file = self.priv_dir / "auditoria.jsonl"

        self.entradas_publicas: List[Dict[str, Any]] = self._load(self.pub_file, [])
        self.entradas_privadas: List[Dict[str, Any]] = self._load(self.priv_file, [])
        self.grafo: Dict[str, Any] = self._load_grafo()

        # Ponte para o grafo neuronal relacional (milk_neural.py) — v2
        self.neural = PonteNeural(self.root)
        # mapa id_entrada → no_id no grafo neuronal (persistido no cofre)
        self._mapa_neural = self._load(self.priv_dir / "mapa_neural.json", {})

    # ---------------- persistência ----------------

    @staticmethod
    def _load(path: Path, default: Any) -> Any:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                return default
        return default

    def _load_grafo(self) -> Dict[str, Any]:
        g = self._load(self.grafo_file, None)
        if not isinstance(g, dict):
            g = {"nos": [], "arestas": [], "meta": {"fonte": "milk_browser"}}
        g.setdefault("nos", [])
        g.setdefault("arestas", [])
        return g

    def _save_all(self) -> None:
        self.pub_file.write_text(
            json.dumps(self.entradas_publicas, ensure_ascii=False, indent=2),
            encoding="utf-8")
        self.priv_file.write_text(
            json.dumps(self.entradas_privadas, ensure_ascii=False, indent=2),
            encoding="utf-8")
        self.grafo_file.write_text(
            json.dumps(self.grafo, ensure_ascii=False, indent=2),
            encoding="utf-8")
        # v2: persiste o mapa browser↔grafo neuronal dentro do cofre suíço
        (self.priv_dir / "mapa_neural.json").write_text(
            json.dumps(self._mapa_neural, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def _audit(self, evento: str, dados: Dict[str, Any]) -> None:
        linha = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "evento": evento,
            **dados,
        }
        with self.audit_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")

    # ---------------- leitura por camadas ----------------

    @staticmethod
    def _sinais(texto: str) -> Dict[str, List[str]]:
        t = " " + (texto or "").lower() + " "
        achados: Dict[str, List[str]] = {}
        for cat, pats in PADROES_SENSIVEIS.items():
            hits = sorted({p for p in pats if re.search(p, t)})
            if hits:
                achados[cat] = hits
        return achados

    def ler_camadas(self, texto: str, contexto: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Lê a entrada pelas 5 camadas e devolve leitura + camada dominante."""
        contexto = contexto or {}
        texto = (texto or "").strip()
        sinais = self._sinais(texto)
        t = texto.lower()
        n_palavras = len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", t))

        leitura: Dict[str, Any] = {
            "camadas": {},
            "camada_dominante": "humana",
            "confianca": 0.4,
            "categorias_sensiveis": sorted(sinais.keys()),
            "nivel_sensibilidade": "baixo",
        }

        tom_intimo = bool(re.search(r"\b(eu|minha|meu|sinto|tenho medo|preciso|ajuda)\b", t))
        leitura["camadas"]["humana"] = {"modo": "intuitivo", "apelo_pessoal": tom_intimo, "sinais": []}

        territoriais = [k for k in ("freguesia", "municipio", "distrito", "lugar", "rua", "festa", "junta")
                        if k in contexto or re.search(rf"\b{k}\b", t)]
        leitura["camadas"]["territorial"] = {"modo": "sistemico", "marcos": territoriais, "sinais": []}

        documentais = bool(re.search(r"\b(fonte|documento|prova|registo|arquivo|citou|disse)\b", t))
        leitura["camadas"]["documental"] = {"modo": "lateral", "tem_fonte": documentais, "sinais": []}

        artisticas = bool(re.search(r"\b(poema|cantiga|imagem|desenho|hist[óo]ria|lenda|sonho|mem[óo]ria)\b", t))
        leitura["camadas"]["artistica"] = {"modo": "rizomatico", "materia_prima_estetica": artisticas, "sinais": []}

        cientificas = bool(re.search(r"\b(estudo|dados|pesquisa|m[ée]todo|evid[êe]ncia|medida|percentagem)\b", t))
        leitura["camadas"]["cientifica"] = {"modo": "conversar", "tem_evidencia": cientificas, "sinais": []}

        pesos = {
            "humana": 2 if tom_intimo else 0,
            "territorial": 2 if territoriais else (1 if texto else 0),
            "documental": 1 if documentais else 0,
            "artistica": 1 if artisticas else 0,
            "cientifica": 1 if cientificas else 0,
        }
        leitura["camada_dominante"] = max(pesos, key=lambda k: pesos[k]) if any(pesos.values()) else "humana"
        leitura["confianca"] = round(min(0.95, 0.35 + sum(pesos.values()) * 0.12 + (0.1 if n_palavras > 25 else 0)), 2)

        alto = bool(sinais.get("menores") or sinais.get("saude") or sinais.get("violencia") or sinais.get("dados_pessoais"))
        leitura["nivel_sensibilidade"] = "alto" if alto else ("medio" if sinais else "baixo")
        return leitura

    # ---------------- gate de sensibilidade ----------------

    def gate(self, leitura: Dict[str, Any]) -> str:
        """Decide o estado após a triagem. IA assistiva: nunca decide, encaminha."""
        if leitura["nivel_sensibilidade"] == "alto":
            return "revisao_humana"      # obrigatório, soberania humana
        if leitura["nivel_sensibilidade"] == "medio":
            return "precisa_consentimento"
        return "triagem"

    # ---------------- ingestão ----------------

    def ingest(self, texto: str, contexto: Dict[str, Any] | None = None) -> Dict[str, Any]:
        """Porta única: recebe, lê, aplica gate, segrega cofre suíço."""
        contexto = contexto or {}
        id_entrada = "BR-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:8]

        leitura = self.ler_camadas(texto, contexto)

        # v2 — gate unificado: união do gate do browser (13 categorias) com o
        # avaliar_sensibilidade() do milk_neural (15 categorias + limitações).
        # Nunca substitui: acrescenta. O nível mais exigente dos dois prevalece.
        leitura["gate_unificado"] = self._gate_unificado(texto, leitura)
        if leitura["gate_unificado"]["nivel_final"] == "alto":
            estado = "revisao_humana"
        elif leitura["gate_unificado"]["nivel_final"] == "medio":
            estado = "precisa_consentimento"
        else:
            estado = self.gate(leitura)

        # v2 — silêncio soberano: entrada vazia é SILENCE, não consentimento,
        # não recusa, não ausência. Não se infere nada; a publicação fica vedada.
        silencio = not (texto or "").strip()
        if silencio:
            estado = "revisao_humana"
            leitura["silencio"] = {
                "choice_state": "SILENCE",
                "semantic_inference": None,
                "publication_authorised": False,
                "nota": "SILENCE ≠ consentimento ≠ recusa ≠ ausência ≠ desconhecido",
            }

        # base privada (cofre suíço): texto bruto, contacto, consentimento, categorias
        reg_priv = {
            "id_entrada": id_entrada,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "texto_bruto": texto,
            "contacto": contexto.get("contacto", ""),
            "consentimento": contexto.get("consentimento", ""),
            "categorias_sensiveis": leitura["categorias_sensiveis"],
            "status": estado,
            "camada_dominante": leitura["camada_dominante"],
            "nucleo": contexto.get("nucleo", "territorial"),
            "freguesia": contexto.get("freguesia", ""),
            "municipio": contexto.get("municipio", ""),
            "necessidade_lida": self._necessidade(leitura),
            # v2 — enriquecimento epistémico (cadeia E0-E3 + estado epistémico)
            "estado_epistemico": "testemunho" if (texto or "").strip() else "metadado",
            "cadeia_evidencia": ["E0", "E1", "E2"],
            "silencio": leitura.get("silencio", {"choice_state": "NAO_SILENCIO"}),
            "gate_unificado": leitura.get("gate_unificado", {}),
        }
        self.entradas_privadas.append(reg_priv)

        # base pública: NUNCA texto bruto, contacto ou categorias sensíveis
        reg_pub = {
            "id_entrada": id_entrada,
            "timestamp": reg_priv["timestamp"],
            "status": estado,
            "camada_dominante": leitura["camada_dominante"],
            "modo_caminhar": MODO_CAMINHAR[leitura["camada_dominante"]],
            "confianca": leitura["confianca"],
            "nucleo": reg_priv["nucleo"],
            "freguesia": reg_priv["freguesia"],
            "municipio": reg_priv["municipio"],
            "resumo_publico": self._resumo_publico(texto),
            "necessidade_lida": reg_priv["necessidade_lida"],
        }
        if estado in ("publicavel", "proposta_territorial", "acao_artistica", "dossie"):
            self.entradas_publicas.append(reg_pub)
            self._sync_grafo(reg_pub)

        # v2 — integração com o grafo neuronal relacional (milk_neural.py):
        # TODA a entrada (mesmo sensível) gera nó operacional interno no grafo
        # real — o texto bruto fica no cofre do próprio grafo (.neural_privado).
        # A matriz de 3 caminhos vira arestas responde_a/afinidade. Nada é
        # publicado: a publicação continua a exigir validar_no_humano().
        resultado_neural = {"integrado": False, "motivo": "entrada_silencio_publicacao_vedada"}
        if not silencio:
            resultado_neural = self.neural.ingerir_no(texto, contexto, leitura, id_entrada, estado)
            if resultado_neural.get("integrado"):
                self._mapa_neural[id_entrada] = resultado_neural["no_id"]
                self.neural.ligar_caminhos(
                    resultado_neural["no_id"], leitura, reg_priv["necessidade_lida"])

        self._audit("ingest", {"id_entrada": id_entrada, "status": estado,
                               "camada": leitura["camada_dominante"],
                               "sensibilidade": leitura["nivel_sensibilidade"],
                               "gate_unificado": leitura["gate_unificado"]["nivel_final"],
                               "grafo_neural": resultado_neural.get("integrado", False)})
        self._save_all()
        return {"id_entrada": id_entrada, "status": estado, "leitura": leitura,
                "grafo_neural": resultado_neural}

    def _gate_unificado(self, texto: str, leitura: Dict[str, Any]) -> Dict[str, Any]:
        """
        v2 — união do gate do browser com avaliar_sensibilidade() do milk_neural.
        Se milk_neural estiver ausente, devolve só o veredicto do browser.
        Nível final = o mais exigente (baixo < medio < alto).
        """
        ordem = {"baixo": 0, "medio": 1, "alto": 2}
        nivel_browser = leitura.get("nivel_sensibilidade", "baixo")
        if _MILK_NEURAL_OK and hasattr(_mn, "avaliar_sensibilidade"):
            try:
                veredicto = _mn.avaliar_sensibilidade(texto)
                nivel_neural = veredicto.get("nivel", "baixo")
                nivel_final = max(nivel_browser, nivel_neural, key=lambda n: ordem.get(n, 0))
                return {
                    "nivel_final": nivel_final,
                    "nivel_browser": nivel_browser,
                    "nivel_milk_neural": nivel_neural,
                    "categorias_browser": leitura.get("categorias_sensiveis", []),
                    "categorias_milk_neural": veredicto.get("categorias", []),
                    "natureza": veredicto.get("natureza", "heuristica_de_triagem"),
                    "requer_revisao_humana": veredicto.get("requer_revisao_humana",
                                                           bool(leitura.get("categorias_sensiveis"))),
                    "limitacoes": veredicto.get("limitacoes", []),
                }
            except Exception:
                pass
        return {"nivel_final": nivel_browser, "nivel_browser": nivel_browser,
                "nivel_milk_neural": "indisponivel",
                "categorias_browser": leitura.get("categorias_sensiveis", []),
                "natureza": "heuristica_de_triagem_browser_apenas"}

    @staticmethod
    def _resumo_publico(texto: str, n: int = 40) -> str:
        palavras = re.findall(r"\S+", (texto or "").strip())
        return " ".join(palavras[:n]) + ("…" if len(palavras) > n else "")

    @staticmethod
    def _necessidade(leitura: Dict[str, Any]) -> str:
        d = leitura["camada_dominante"]
        if d == "humana" and leitura["camadas"]["humana"].get("apelo_pessoal"):
            return "cuidado_imediato"
        if d in ("territorial", "artistica"):
            return "resposta_territorial"
        if d in ("documental", "cientifica"):
            return "documentacao_financiamento"
        return "leitura_aberta"

    # ---------------- matriz de 3 caminhos ----------------

    def caminhos(self, id_entrada: str) -> Dict[str, Any]:
        reg = next((e for e in self.entradas_privadas if e["id_entrada"] == id_entrada), None)
        if not reg:
            return {"erro": "entrada não encontrada"}
        necessidade = reg.get("necessidade_lida", "leitura_aberta")
        matriz = {
            nome: {
                "descricao": cfg["descricao"],
                "estados_alvo": cfg["estados"],
                "min_arestas": cfg["min_arestas"],
                "necessidade_dominante": nome == necessidade,
            }
            for nome, cfg in CAMINHOS.items()
        }
        return {"id_entrada": id_entrada, "necessidade_lida": necessidade, "matriz": matriz}

    # ---------------- sincronização com o grafo neuronal ----------------

    def _sync_grafo(self, reg_pub: Dict[str, Any]) -> None:
        """
        Só entradas publicáveis entram no grafo (cofre suíço aplicado à rede).
        Arestas ligam SITUAÇÕES/NECESSIDADES, nunca pessoas (R-G3).
        """
        id_no = "no_" + reg_pub["id_entrada"]
        no = {
            "id": id_no,
            "tipo": "situacao",
            "status": reg_pub["status"],               # 13 estados de decisão
            "camada": reg_pub["camada_dominante"],
            "modo_caminhar": reg_pub["modo_caminhar"],
            "necessidade": reg_pub["necessidade_lida"],
            "freguesia": reg_pub.get("freguesia", ""),
            "municipio": reg_pub.get("municipio", ""),
            "confianca": reg_pub.get("confianca", 0.4),
            "origem": "milk_browser",
        }
        self.grafo["nos"] = [n for n in self.grafo["nos"] if n["id"] != id_no] + [no]

        # mínimo de 3 arestas por necessidade lida (matriz dos 3 caminhos)
        novas = []
        for caminho in CAMINHOS:
            destino = "necessidade_" + caminho
            novas.append({
                "origem": id_no,
                "destino": destino,
                "tipo": "→" if caminho == reg_pub["necessidade_lida"] else "?",
                "camada": reg_pub["camada_dominante"],
            })
        self.grafo["arestas"] = [a for a in self.grafo["arestas"] if a["origem"] != id_no] + novas
        self._audit("grafo_sync", {"id_no": id_no, "arestas": len(novas)})

    # ---------------- hipótese assistiva (Ollama local) ----------------

    def hipotese(self, texto: str) -> Dict[str, Any]:
        """Hipótese via modelo local (mistral:latest, porta 11434). Fallback heurístico."""
        leitura = self.ler_camadas(texto)
        prompt = (
            "Sistema:\n" + REGRAS_HIPOTESE + "\n\n"
            "Leitura por camadas: " + json.dumps(leitura, ensure_ascii=False) + "\n"
            "Propõe UMA hipótese de situação (não sobre a pessoa) e o caminho da matriz "
            "(cuidado_imediato / resposta_territorial / documentacao_financiamento).\n\n"
            "Entrada:\n" + texto
        )
        try:
            import urllib.request
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps({
                    "model": "mistral:latest",
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.3},
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=90) as r:
                resp = json.loads(r.read().decode("utf-8"))
            return {"fonte": "ollama_local", "hipotese": resp.get("response", "").strip(), "leitura": leitura}
        except Exception as e:
            return {
                "fonte": "heuristica_fallback",
                "erro_ollama": str(e),
                "hipotese": (
                    "Situação lida na camada '" + leitura["camada_dominante"] +
                    "' (confiança " + str(leitura["confianca"]) + "). "
                    "Caminho sugerido pela matriz: " + self._necessidade(leitura) + "."
                ),
                "leitura": leitura,
            }

    # ---------------- revisão humana soberana ----------------

    def revisar(self, id_entrada: str, novo_estado: str, nota: str = "") -> Dict[str, Any]:
        if novo_estado not in ESTADOS_DECISAO:
            return {"erro": "estado inválido", "estados": ESTADOS_DECISAO}
        for reg in self.entradas_privadas:
            if reg["id_entrada"] == id_entrada:
                reg["status"] = novo_estado
                reg["nota_revisao"] = nota
                reg["revisado_em"] = datetime.now(timezone.utc).isoformat()
                self._audit("revisao_humana", {"id_entrada": id_entrada, "novo_estado": novo_estado})
                if novo_estado in ("publicavel", "proposta_territorial", "acao_artistica", "dossie"):
                    reg_pub = next((p for p in self.entradas_publicas if p["id_entrada"] == id_entrada), None)
                    if reg_pub is None:
                        reg_pub = {
                            "id_entrada": id_entrada,
                            "timestamp": reg["timestamp"],
                            "status": novo_estado,
                            "camada_dominante": reg["camada_dominante"],
                            "modo_caminhar": MODO_CAMINHAR[reg["camada_dominante"]],
                            "confianca": 0.6,
                            "nucleo": reg.get("nucleo", "territorial"),
                            "freguesia": reg.get("freguesia", ""),
                            "municipio": reg.get("municipio", ""),
                            "resumo_publico": self._resumo_publico(reg.get("texto_bruto", "")),
                            "necessidade_lida": reg.get("necessidade_lida", "leitura_aberta"),
                        }
                        self.entradas_publicas.append(reg_pub)
                    else:
                        reg_pub["status"] = novo_estado
                    self._sync_grafo(reg_pub)
                # v2 — revisão propagada ao grafo neuronal real: só
                # validar_no_humano() pode promover um nó a publicável.
                no_id = self._mapa_neural.get(id_entrada, "")
                if no_id:
                    decisao_neural = ("aprovar" if novo_estado in
                                      ("publicavel", "proposta_territorial",
                                       "acao_artistica", "dossie") else "rejeitar")
                    self.neural.validar_humano(
                        no_id, revisor="revisor_humano_milk_browser",
                        decisao=decisao_neural, justificacao=nota,
                        resumo_publico=self._resumo_publico(reg.get("texto_bruto", "")))
                self._save_all()
                return {"ok": True, "id_entrada": id_entrada, "status": novo_estado,
                        "no_grafo_neural": no_id}
        return {"erro": "entrada não encontrada"}

    # ---------------- exportação pública ----------------

    def exportar_publico(self) -> List[Dict[str, Any]]:
        """Exporta APENAS campos públicos. Texto bruto e contacto nunca saem."""
        campos_publicos = ("id_entrada", "timestamp", "status", "camada_dominante",
                           "modo_caminhar", "confianca", "nucleo", "freguesia",
                           "municipio", "resumo_publico", "necessidade_lida")
        return [{k: e[k] for k in campos_publicos if k in e} for e in self.entradas_publicas]


# ---------------------------------------------------------------------------
# CLI — um comando, uma janela, só o necessário (protocolo neurodivergente)
# ---------------------------------------------------------------------------

def main() -> None:
    args = sys.argv[1:]
    if not args:
        print("uso: milk_browser.py <ingest|listar|revisar|caminhos|hipotese|grafo|grafo_neural|contradicoes|exportar_publico|auditoria> [...]")
        return
    cmd, browser = args[0], MilkBrowser(Path(__file__).resolve().parent)

    if cmd == "ingest" and len(args) >= 2:
        print(json.dumps(browser.ingest(" ".join(args[1:])), ensure_ascii=False, indent=2))
    elif cmd == "listar":
        for e in browser.entradas_privadas:
            print(e["id_entrada"], e["status"], e["camada_dominante"])
    elif cmd == "revisar" and len(args) >= 3:
        print(json.dumps(browser.revisar(args[1], args[2], args[3] if len(args) > 3 else ""), ensure_ascii=False))
    elif cmd == "caminhos" and len(args) >= 2:
        print(json.dumps(browser.caminhos(args[1]), ensure_ascii=False, indent=2))
    elif cmd == "hipotese" and len(args) >= 2:
        print(json.dumps(browser.hipotese(" ".join(args[1:])), ensure_ascii=False, indent=2))
    elif cmd == "grafo":
        print(json.dumps({"nos": len(browser.grafo["nos"]), "arestas": len(browser.grafo["arestas"])}, ensure_ascii=False))
    elif cmd == "grafo_neural":      # v2: estado do GrafoNeuronal real
        print(json.dumps(browser.neural.status(), ensure_ascii=False, indent=2))
    elif cmd == "contradicoes":      # v2: contradições preservadas, não resolvidas
        print(json.dumps(browser.neural.contradicoes(), ensure_ascii=False, indent=2))
    elif cmd == "exportar_publico":
        print(json.dumps(browser.exportar_publico(), ensure_ascii=False, indent=2))
    elif cmd == "auditoria":
        p = browser.audit_file
        print(p.read_text(encoding="utf-8") if p.exists() else "(sem auditoria)")
    else:
        print("comando inválido ou argumentos em falta")


if __name__ == "__main__":
    main()