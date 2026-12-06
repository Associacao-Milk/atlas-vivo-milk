# FICHEIRO: biblioteca_seed.py — guardar em C:\Users\Utilizador\MILK_AI_STATE_CANONICO\src (entrega 2026-09-21)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
biblioteca_seed.py — Ingestão da BIBLIOTECA DO AUTOR na MILK IA

Injeta a dissertação de mestrado do autor na rede neuronal como BIBLIOTECA
(obra integral, metadados, conceitos) e como FUNDAÇÃO NEURAL (os conceitos
tornam-se operadores do grafo).

Obra: "A DIALOGIA LÚDICA DO PROFESSOR DE CURSINHO PRÉ-VESTIBULAR: QUE
DIÁLOGO É ESTE?" — Eduardo Mauricio Vieira Cabral, Universidade Metodista
de São Paulo, Mestrado em Educação, Linha: Formação de Educadores, 2009.
Orientação: Profª. Drª. Jane Soares de Almeida. Banca: Joaquim Barbosa
(UMESP), Luciana Maria Giovanni (PUC-SP).

A ponte para a MILK IA: a dialogia como CONSTRUCTO DE RELAÇÕES e a estética
da linguagem. As arestas do grafo ligam situações e necessidades — dialogia
é exatamente isso: relação, não substância de pessoas.

Idempotente. Só acrescenta. Licença da dissertação: do autor (uso interno
MILK; citação obrigatória).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

FONTE = "biblioteca_seed:dissertacao_mestrado:2009:2026-09-20"

OBRA = {
    "titulo": "A dialogia lúdica do professor de cursinho pré-vestibular: que diálogo é este?",
    "autor": {
        "nome_completo": "Eduardo Mauricio Vieira Cabral e Araujo",
        "nome_artistico": "Eduardo Mauer",
        "orcid": "https://orcid.org/0009-0007-6892-6570",
    },
    "instituicao": "Universidade Metodista de São Paulo — Faculdade de Humanidades e Direito",
    "programa": "Mestrado em Educação — Linha de Pesquisa: Formação de Educadores",
    "ano": 2009,
    "local": "São Bernardo do Campo",
    "orientacao": "Profª. Drª. Jane Soares de Almeida",
    "banca": ["Profª. Drª. Jane Soares de Almeida (UMESP)",
              "Prof. Dr. Joaquim Barbosa (UMESP)",
              "Profª. Drª. Luciana Maria Giovanni (PUC-SP)"],
    "qualificacao": "19/11/2008",
    "epigrafe": ("Manoel de Barras — 'Retrato quase apagado em que se pode ver "
                 "perfeitamente nada': Desexplicar — tanto quanto escurecer acende "
                 "os vaga-lumes... Escurecer as relações entre os termos em vez de "
                 "aclará-los."),
}

AUTORIDADE_GESTAO = {
    "entidade": "Associação MILK — Movimento de Intervenções e Linguagens Kulturais e Arte",
    "nipc": "518706451",
    "gestao": "a Associação MILK mantém a gestão do autor e da obra na MILK IA",
    "website": "https://associacaomilk.pt",
    "github": "https://github.com/milkivc",
    "codeberg": "https://codeberg.org/associacaomilk",
    "zenodo": "https://zenodo.org/communities/associacaomilk",
}

# Núcleo conceptual verificado por OCR na obra (110 páginas)
CONCEITOS = [
    {"nome": "Dialogia lúdica", "peso": "conceito central da tese",
     "definicao": ("a dialogia (Bakhtin) em regime de jogo (lúdico): o ouvinte torna-se "
                   "interlocutor ao criar a sua própria enunciação; espontaneidade e "
                   "criatividade geradoras de soluções criadas no ato da aula"),
     "autores": ["Bakhtin", "Huizinga", "Alcuíno"],
     "citacao": ("O que impera nessa dialogia é exatamente a espontaneidade e a "
                 "criatividade, geradores de soluções e possibilidades criadas no ato "
                 "da aula (obra, p.66)")},
    {"nome": "Estética da linguagem", "peso": "campo",
     "definicao": ("a linguagem como criação estética e não só instrumento; parente da "
                   "epígrafe de Manoel de Barros: desexplicar, escurecer as relações "
                   "entre os termos, relacionamento voluptuoso com as palavras"),
     "autores": ["Bakhtin (estética da criação verbal)", "Manoel de Barros"],
     "citacao": ""},
    {"nome": "Dialogia como constructo de relações", "peso": "ponte MILK",
     "definicao": ("a dialogia não é propriedade de pessoas — é RELAÇÃO entre enunciações. "
                   "É exatamente por isto que no grafo MILK as arestas ligam SITUAÇÕES e "
                   "NECESSIDADES, nunca pessoas (R-G3): a relação precede os termos"),
     "autores": ["Bakhtin", "Voloshinov (signo social)"],
     "citacao": ("não se engloba tudo num conjunto uniforme; analisa-se para enriquecer "
                 "as diferenças... erigir conhecimentos e não muralhas (obra, p.78)")},
    {"nome": "Alteridade", "peso": "núcleo ético",
     "definicao": ("o outro como co-autor do sentido; todos possuidores de uma voz, de "
                   "um ouvir, de um diálogo — sem sujeitos padronizados"),
     "autores": ["Bakhtin"],
     "citacao": ""},
    {"nome": "Polifonia", "peso": "estrutura",
     "definicao": "várias vozes independentes que coexistem sem colapsar numa só",
     "autores": ["Bakhtin"],
     "citacao": ""},
    {"nome": "Deve-se ensinar divertindo", "peso": "raiz histórica",
     "definicao": ("Alcuíno a Carlos Magno (LAUAND, 1990, p.121): o lúdico como forma "
                   "de estimular a construção de conhecimento desde a era medieval"),
     "autores": ["Alcuíno"],
     "citacao": ""},
    {"nome": "Processos de figuração", "peso": "interação",
     "definicao": ("interlocutores representam-se uns diante dos outros de determinada "
                   "maneira (Goffman apud Koch, 2007)"),
     "autores": ["Goffman", "Koch"],
     "citacao": ""},
]

CORPUS_TEORICO = {
    "Bakhtin": "dialogia, alteridade, polifonia, estética da criação verbal, arquitetônica",
    "Voloshinov": "signo ideológico e social da linguagem",
    "Huizinga": "homo ludens — o jogo como elemento da cultura",
    "Vygotsky": "jogo e desenvolvimento/aprendizagem",
    "Freire": "pedagogia do diálogo e da escuta",
    "Goffman": "figuração e apresentação do eu",
    "Manoel de Barros": "epígrafe — desexplicar, escurecer as relações entre os termos",
    "Alcuíno": "deve-se ensinar divertindo",
}

# Como os conceitos da dissertação se tornam OPERADORES NEURAIS da MILK IA
PONTE_NEURAL = [
    ("dialogia lúdica", "Sonda Multiescuta (Schaeffer) + lúdico: a escuta da IA é "
     "dialógica — o território é interlocutor que cria a sua própria enunciação, "
     "não objeto observado"),
    ("dialogia como relações", "R-G3 na raiz: arestas ligam situações e necessidades "
     "porque a relação precede os termos — descoberto na tese antes de existir o grafo"),
    ("alteridade", "Cuidado Humano e Eco-Reverberação: o outro como co-autor; "
     "a IA nunca decide sobre o que só o humano pode decidir (R-G1)"),
    ("polifonia", "contradições coexistem genealogicamente (Llansol/BOTH): o grafo "
     "guarda vozes dissonantes sem colapsar a síntese (Camus)"),
    ("estética da linguagem", "camada artistica de leitura (rizomática): a forma "
     "estética como modo de conhecimento, não ornamento"),
    ("deve-se ensinar divertindo", "Campo do Possível (SESC/Dumazedier): descanso + "
     "divertimento + desenvolvimento como fundamento dos dispositivos territoriais"),
    ("desexplicar (Manoel de Barros)", "wabi-sabi/glitch da transposição: escurecer as "
     "relações entre os termos em vez de aclará-las — nem toda relação precisa de "
     "explicação para ser verdadeira"),
]


class BibliotecaSeed:
    """Mesma estratégia de 3 modos do desenho_seed.py (milk_neural → JSON)."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.modo = "json"
        self.grafo_api = None
        try:
            import milk_neural as mn
            self.grafo_api = mn.GrafoNeuronal(self.root)
            self.modo = "milk_neural"
        except Exception:
            self.modo = "json"
        self.grafo_file = self.root / "grafo_milk.json"
        self._json = self._ler()

    def _ler(self) -> Dict[str, Any]:
        g: Dict[str, Any] = {}
        if self.grafo_file.exists():
            try:
                g = json.loads(self.grafo_file.read_text(encoding="utf-8"))
            except Exception:
                g = {}
        g.setdefault("nos", [])
        g.setdefault("arestas", [])
        return g

    def no(self, id_no: str, texto: str, tipo: str, camada: str = "documental",
           estado_epistemico: str = "facto_fonte") -> str:
        if self.modo == "milk_neural":
            pac = self.grafo_api.adicionar_no(
                texto, camada=camada, fonte=FONTE, node_type=tipo,
                estado_epistemico=estado_epistemico)
            return pac["publico"]["id"]
        if not any(n.get("id") == id_no for n in self._json["nos"]):
            self._json["nos"].append({
                "id": id_no, "tipo": tipo, "texto": texto, "camada": camada,
                "estado_epistemico": estado_epistemico, "fonte": FONTE,
                "data": datetime.now(timezone.utc).isoformat()})
        return id_no

    def aresta(self, origem: str, destino: str, tipo: str, notas: str = "") -> None:
        if self.modo == "milk_neural":
            try:
                self.grafo_api.ligar_nos(origem, destino, tipo_relacao=tipo,
                                         camada="documental",
                                         estado_epistemico="facto_fonte",
                                         validacao_humana="aprovada", notas=notas)
            except Exception:
                pass
        else:
            chave = f"{origem}|{tipo}|{destino}"
            if not any(a.get("chave") == chave for a in self._json["arestas"]):
                self._json["arestas"].append({
                    "chave": chave, "origem": origem, "destino": destino,
                    "tipo": tipo, "notas": notas, "fonte": FONTE})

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


def ingest(root: Path) -> Dict[str, Any]:
    bs = BibliotecaSeed(root)

    bib = bs.no("biblioteca_do_autor",
                "Biblioteca pessoal e de pesquisa do autor (Eduardo Mauer), "
                "gerida pela Associação MILK (NIPC " + AUTORIDADE_GESTAO["nipc"] + ").",
                tipo="biblioteca")
    autor = bs.no("autor_biblioteca",
                  json.dumps({**OBRA["autor"], **AUTORIDADE_GESTAO}, ensure_ascii=False),
                  tipo="autoridade", camada="humana", estado_epistemico="metadado")
    bs.aresta(bib, autor, "gerida_por")

    obra = bs.no("dissertacao_mestrado_2009", json.dumps(OBRA, ensure_ascii=False),
                 tipo="obra_integral", estado_epistemico="facto_fonte")
    bs.aresta(bib, obra, "contem")

    for nome, campos in CORPUS_TEORICO.items():
        n = bs.no("teoria_" + nome.replace(" ", "_")[:24],
                  f"{nome}: {campos}", tipo="corpus_teorico", estado_epistemico="facto_fonte")
        bs.aresta(obra, n, "funda_se_em")

    for c in CONCEITOS:
        nc = bs.no("conceito_" + c["nome"].replace(" ", "_")[:28],
                   json.dumps(c, ensure_ascii=False),
                   tipo="conceito", estado_epistemico="facto_fonte")
        bs.aresta(obra, nc, "define")
        for a in c["autores"]:
            bs.aresta(bs.no("teoria_" + a.replace(" ", "_")[:24], a,
                            tipo="corpus_teorico"), nc, "opera_em", notas="[REF] atribuição honesta")

    # a ponte neural: os conceitos da tese tornam-se operadores da MILK IA
    for origem_conceito, operacao in PONTE_NEURAL:
        nc = "conceito_" + origem_conceito.split(" ")[0][:28]
        pn = bs.no("ponte_neural_" + origem_conceito.replace(" ", "_")[:24],
                   f"[ENG] transposição MILK da tese: {operacao}",
                   tipo="ponte_neural", camada="cientifica", estado_epistemico="inferencia_ia")
        bs.aresta(bs.no(nc, origem_conceito, tipo="conceito", estado_epistemico="facto_fonte"),
                  pn, "transposto_em", notas="validação humana pendente da transposição")

    return bs.guardar()


def main() -> None:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(json.dumps(ingest(root), ensure_ascii=False, indent=2))
    print("Dissertação ingerida como biblioteca e fundação neural. "
          "'Que diálogo é este?' — o grafo é a resposta em construção.")


if __name__ == "__main__":
    main()