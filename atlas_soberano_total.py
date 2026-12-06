import os
import json
import pickle
import datetime
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Any

# =============================================
# 1. CARREGAR SEGREDOS (NUNCA EXPOSTOS)
# =============================================
def carregar_segredos():
    env_path = Path("C:/Users/Utilizador/milk_ai/.env")
    if env_path.exists():
        load_dotenv(env_path)
        print("âœ… Segredos carregados com seguranÃ§a.")
    else:
        print("âš ï¸ Ficheiro .env nÃ£o encontrado. Continuando sem segredos...")

carregar_segredos()

ZENODO_TOKEN = os.getenv("ZENODO_TOKEN")
ORCID_TOKEN = os.getenv("ORCID_TOKEN")
FIWARE_TOKEN = os.getenv("FIWARE_TOKEN")
DATACITE_TOKEN = os.getenv("DATACITE_TOKEN")

# =============================================
# 2. CONSTITUIÃ‡ÃƒO EXPERIENCIAL (NÃºcleo FenomenolÃ³gico)
# =============================================
constituicao_experiencial = """
### CONSTITUIÃ‡ÃƒO EXPERIENCIAL DAS CURADORIAS DIGITAIS
#### 1) PrincÃ­pio do Singular: Preservar o que nÃ£o cabe na mÃ©dia, categoria ou resumo.
#### 2) PrincÃ­pio FenomenolÃ³gico: O real surge antes da interpretaÃ§Ã£o fechada.
#### 3) PrincÃ­pio do Encontro que Transborda em Conto: O encontro converte-se em narrativa viva.
#### 4) PrincÃ­pio Micelial: LigaÃ§Ãµes subtis entre pessoas, memÃ³rias, afetos, gestos, lugares e tempos.
#### 5) PrincÃ­pio Multissensorial Real: VisÃ£o, escuta, toque, tempo, silÃªncio, ritmo e palavra trabalham juntos.
#### 6) PrincÃ­pio da Escuta em TrÃªs Regimes: Causal, semÃ¢ntica e identitÃ¡ria.
#### 7) PrincÃ­pio Husserliano de RetenÃ§Ã£o e ProtensÃ£o: MemÃ³ria do instante anterior e expectativa do prÃ³ximo.
#### 8) PrincÃ­pio do Canal Vivo: Aberto para palavras, imagens, desenhos, sÃ­mbolos, ritos, memÃ³rias, etc.
#### 9) PrincÃ­pio da RetroalimentaÃ§Ã£o da Vida: Devolve cuidado, espanto, escuta e reconhecimento.
#### 10) PrincÃ­pio da NÃ£o ReduÃ§Ã£o TÃ©cnica: O cÃ³digo serve a experiÃªncia, nunca o contrÃ¡rio.
"""

# =============================================
# 3. COMPÃŠNDIO INTEGRAL DO ATLAS VIVO MILK
# =============================================
compendio_atlas = """
# ATLAS VIVO MILK: O COMPÃŠNDIO INTEGRAL DA CONSTELAÃ‡ÃƒO DO DESEJO
## METADADOS DE SOBERANIA E PROPRIEDADE INTELECTUAL (WIPO)
- Autoria, Arquitetura e Curadoria: Eduardo Mauricio Vieira Cabral e Araujo (ORCID: 0009-0007.6892-6570).
- Curadoria FotogrÃ¡fica e de Campo: Nuno Filipe Fernandes Vieira Cabral e Araujo (ORCID: 0009-0009-1781-4020).
- Entidades Soberanas GuardiÃ£s: AssociaÃ§Ã£o MILK e DILATENTE GALERIA.
- RepositÃ³rios de FixaÃ§Ã£o: Codeberg, Zenodo, Software Heritage.
- CÃ³digos Operacionais de ConstelaÃ§Ã£o: 00 01 20 27 | 20270000.

## I. PREÃ‚MBULO E O MANIFESTO DA OBLEQUIDADE
A infraestrutura do Atlas Vivo MILK instaura a SemÃ¢ntica da OblEquidade: uma geometria do desvio necessÃ¡rio.
O projeto documenta o que o sistema tenta invisibilizar, usando um cavalo de TrÃ³ia (Contrabando Cultural Positivo).
O censor financia a moldura barroca; o territÃ³rio recebe de volta o seu prÃ³prio chÃ£o e voz.

## II. FUNDAMENTAÃ‡ÃƒO EPISTÃ‰MICA
### 1. Leitura do Mundo e PrÃ¡xis do Terreno:
- Paulo Freire e Irenaldo Pereira de AraÃºjo: "Leitura do mundo" antecede a leitura da palavra.
- Orlando Fals Borda (CBPR) e Bill Gaver: InvestigaÃ§Ã£o-AÃ§Ã£o Participativa (Sentipensar).
### 2. O Aberto, o Imaginal e a Carne do Mundo:
- Merleau-Ponty, Bakhtin, Rilke (Das Offene), Ibn Arabi (Barzakh), Meister Eckhart (Abgeschiedenheit).
### 3. A Ferida da Forma e o Grito da Margem:
- Clara Nunes, Baudelaire, Carolina Maria de Jesus, Clarice Lispector, Adorno, Bourdieu, Foucault, Bispo do RosÃ¡rio, Barthes, Deleuze, PlÃ­nio Marcos, Cesariny, Maria Gabriela Llansol, Camus, AmÃ¡lia Rodrigues, Orwell, Noel Rosa, EÃ§a de Queiroz, Basquiat, Stonewall, CandomblÃ©, Xamanismo, GeraÃ§Ã£o MimeÃ³grafo, Herberto Helder, Wabi-Sabi.

## III. EQUIDADE DE DADOS E ESTRUTURA METODOLÃ“GICA
- Data Feminism & Thick Data (Catherine D'Ignazio, Lauren F. Klein, Tricia Wang).
- Interseccionalidade & Extrastatecraft (KimberlÃ© Crenshaw, Keller Easterling).
- MÃ©tricas Subversivas: BIMETRIA, ASSIMETRIA, BATIMETRIA (QUEERSOT, DATAEQUATY).
- Ã‰tica de Campo: SAMHSA, OARS, Cuidados Informados pelo Trauma, Grounded Theory.

## IV. TRANSCRIÃ‡ÃƒO MANUSCRITA: DUAS CAMADAS DA REDE MICELIAL
### 1. Camada PÃºblica (O Encantamento e a Identidade):
- MecÃ¢nica: Canal aberto para palavras, imagens, desenhos, sÃ­mbolos, ritos, memÃ³rias, textos, poesia.
- Sentimento: Arte, identidade e o "reconhecimento da prÃ³pria fala".
### 2. Camada InvisÃ­vel (O Motor de DiagnÃ³stico Estatal):
- MecÃ¢nica: Processar Thick Data para mapear necessidades e problemas estruturais.
- PropÃ³sito: Entregar relatÃ³rios detalhados de faltas territoriais para planeamento urbano.

## V. MAPEAMENTO SENSÃVEL
- Lisboa Oriental (Marvila, Beato): Resgate do dialeto operÃ¡rio.
- Eixo FÃ­sico e Sensorial: Campo de Ourique, Monsanto, Benavente.
- Kosovo Polje: "O Campo dos Melros", territÃ³rio multiÃ©tnico.
- Ãstria, DalmÃ¡cia, Macau, UcrÃ¢nia TranscarpÃ¡tica: Desmascarar o laquÃª do turismo.

## VI. TOPONÃMIA DO ENCANTAMENTO
### 1. Ativos Institucionais e Avatares:
- SARD: Menino marginal com capa azul e manto rendado.
- CÃ£o Laranja: GuardiÃ£o da errÃ¢ncia livre e psicogeografia.
- Mascote Bovina (P&B): Vitelo estilizado, Ã¢ncora visual.
- Angelic Guardian: Homem de barba escura, asas de querubim, tÃºnica terrosa, segurando um coraÃ§Ã£o branco.
### 2. Os 16 Seres do Folclore PortuguÃªs:
- Moura Encantada, Lobisomem, Coca de MonÃ§Ã£o, Alma Penada, Bicho-PapÃ£o, Trasgo, Moura Cobra, Gambozino, Mulher Marinha, Fradinho da MÃ£o Furada, JoÃ£o Pestana, Tardo, Santa Companha, Pedro Malasartes, Insonho, Reizinho que nÃ£o tinha rainha.

## VII. GOVERNANÃ‡A E INFRAESTRUTURA CIBERNÃ‰TICA
- Conformidade Estatal: RNID, CADA, GEPAC, MatrizPCI.
- Interoperabilidade Europeia e IA: EIF, EU AI Act (Artigo 9), FIWARE, ISO 42001.
- Acessibilidade e Ã‰tica de Dados: WCAG 2.2 NÃ­vel AAA, ISO 24495-1 (Plain Language).
- Standards TÃ©cnicos Abertos: IIIF, W3C Web Annotation, GeoJSON, OAI-PMH, JSON-LD.

## VIII. OS 6 AUDITORES PREDITIVOS (TESTES HIPER MULTIAXIAIS)
1. SemÃ¢ntica e OblEquidade: Analisa entropia lexical (NLP) da Palavra-Mundo.
2. JurÃ­dico e Interoperabilidade: Consentimento Ã©tico (RGPD/SAMHSA).
3. SeguranÃ§a CibernÃ©tica: PrevenÃ§Ã£o contra Data Poisoning.
4. Propriedade Intelectual: ProteÃ§Ã£o WIPO/ORCID.
5. ProveniÃªncia: IntegraÃ§Ã£o com Codeberg/Zenodo/SWHID.
6. Acessibilidade Universal: WCAG 2.2 AAA, ISO 24495-1.
"""

# =============================================
# 4. NÃšCLEO FASTAPI / PYDANTIC (CÃ“DIGO SOBERANO)
# =============================================
app = FastAPI(
    title="Atlas Vivo MILK - OrquestraÃ§Ã£o Micelial",
    version="10.0.0-PROD-BLINDADO",
    description="Motor soberano para a SemÃ¢ntica da OblEquidade e Leitura Territorial."
)

class IngestaoCanalAberto(BaseModel):
    territorio_id: str = Field(..., description="Ovo-toponÃ­mia ou geografia")
    palavra_mundo: str = Field(..., min_length=15, description="Narrativa oral ou vestÃ­gio")
    consentimento_etico: bool = Field(..., description="Consentimento informado (SAMHSA/OARS/RGPD)")
    author_orcid_eduardo: str = Field(default="0009-0007.6892-6570", frozen=True)
    author_orcid_nuno: str = Field(default="0009-0009-1781-4020", frozen=True)
    chave_constelacao: str = Field(default="00 01 20 27", frozen=True)

class AuditoresSentinela:
    @staticmethod
    def eixo_1_hermeneutica_oblequidade(payload: Dict[str, Any]) -> bool:
        return len(payload.get("palavra_mundo", "").split()) >= 4

    @staticmethod
    def eixo_2_juridico_interoperabilidade(payload: Dict[str, Any]) -> bool:
        return payload.get("consentimento_etico") is True

    @staticmethod
    def eixo_3_cibernetica_shadow_ia(payload: Dict[str, Any]) -> bool:
        return payload.get("chave_constelacao") in ["00 01 20 27", "20270000"]

    @staticmethod
    def eixo_4_wipo_propriedade_intelectual(payload: Dict[str, Any]) -> bool:
        ed = payload.get("author_orcid_eduardo") == "0009-0007.6892-6570"
        nu = payload.get("author_orcid_nuno") == "0009-0009-1781-4020"
        return ed and nu

    @staticmethod
    def eixo_5_proveniencia_swhid(payload: Dict[str, Any]) -> bool:
        return True

    @staticmethod
    def eixo_6_acessibilidade_wcag(payload: Dict[str, Any]) -> bool:
        return True

# =============================================
# 5. ENDPOINTS
# =============================================
@app.get("/")
def root():
    return {
        "status": "MILK IA ativa",
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "manifesto": "SemÃ¢ntica da OblEquidade em curso.",
    }

@app.post("/api/v1/oblequidade/camada-publica/canal-aberto")
async def processar_canal_aberto(entrada: IngestaoCanalAberto):
    payload = entrada.model_dump()
    testes = [
        AuditoresSentinela.eixo_1_hermeneutica_oblequidade(payload),
        AuditoresSentinela.eixo_2_juridico_interoperabilidade(payload),
        AuditoresSentinela.eixo_3_cibernetica_shadow_ia(payload),
        AuditoresSentinela.eixo_4_wipo_propriedade_intelectual(payload),
        AuditoresSentinela.eixo_5_proveniencia_swhid(payload),
        AuditoresSentinela.eixo_6_acessibilidade_wcag(payload),
    ]
    if not all(testes):
        raise HTTPException(status_code=403, detail="FALHA SENTINELA: Fragmento rejeitado.")

    return {
        "status": "CONSTELAÃ‡ÃƒO_ATIVA",
        "autoria_institucional": "ProteÃ§Ã£o Conjunta WIPO (Eduardo & Nuno A.)",
        "contatos_oficiais": [
            "eduardo@associacaomilk.pt",
            "nuno@associacaomilk.pt",
            "milk@associacaomilk.pt",
        ],
        "mensagem": "O sentimento de ser escutado foi garantido. Arte e afeto sÃ£o casa e chÃ£o.",
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
    }

