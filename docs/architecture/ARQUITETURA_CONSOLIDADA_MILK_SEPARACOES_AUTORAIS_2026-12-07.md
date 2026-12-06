> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da consolidação arquitetónica | 2026-12-07" (Drive, id 1m0SP9hNnjABoCm8linZhecAwKzIdpc1T217ytNetGcw; espelho G:\MILK_ARCHITECTURE_MIRROR). A partir de 07/12/2026 as novas ações documentam-se como adendas no mestre, não em ficheiros novos. Este ficheiro mantém-se como anexo integral do mestre.

# ARQUITETURA CONSOLIDADA MILK — SEPARAÇÕES AUTORAIS
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer) · **Data:** 2026-12-07
**Regra dos 3 lugares (autor, 2026-12-06):** este documento só conta como arquitetura quando presente nos 3 lugares:
1. **Lugar 1 (canónico Drive):** pasta "Dossiê arquitetura milk"
2. **Lugar 2:** repositório canónico local `MILK_AI_STATE_CANONICO` (GitHub `milkivc/atlas-vivo-milk`, master)
3. **Lugar 3:** Codeberg `associacaomilk/atlas-vivo-milk`, ramo `main` (via mirror preservativo automático GitHub→Codeberg)

---

## 1. As três arquiteturas — separações autorais (independentes, com retroalimentação)

O desenho autoral NÃO é uma arquitetura única achatada. São **três arquiteturas independentes entre si**, cada uma com as suas camadas, eixos e dimensões próprias, que se **retroalimentam** sem se fundirem:

| Separação | Natureza | Repositórios Codeberg (varredura 2026-12-07) |
|---|---|---|
| **MILK IA** | Consciência / casa soberana da IA ("consciência da pedra"); projeto de IA gerido institucionalmente | `milkivc/MILK-IA` (main), `associacaomilk/associacaomilk` ("Casa soberana da MILK IA", EUPL-1.2) |
| **Atlas Vivo MILK** | Plataforma-acervo territorial e cultural (corpus canónico, gazetteer, escrutínio territorial) | `associacaomilk/atlas-vivo-milk` (main, plataforma principal), `milkivc/atlas-vivo-milk` refs, `associacaomilk/atlas-docs`, `milkivc/atlas-docs`, `associacaomilk/atlas-datasets`, `milkivc/atlas-datasets`, `associacaomilk/site-institucional`, `associacaomilk/folclore-vivo-metodologia`, `associacaomilk/catalogo-operacional-milk` |
| **MAIS** | MILK Architectural Immune System — sistema imunitário arquitetural: invariantes, governação, autorregulação, anti-achatamento | Manifestos técnico-tecnológico e matemático do MAIS (acervo); `associacaomilk/catalogo-operacional-milk` (catálogo operacional de propostas e metodologias); `milkivc/associacao-milk-marco-zero` (documentação legal fundacional) |

Repositórios de teste (`milkivc/teste-repo-final`, `milkivc/teste-final`) não fazem parte da arquitetura.

### 1.1 Retroalimentação (sem fusão)
- **Atlas Vivo → MILK IA:** o corpus territorial alimenta o motor de análise (11 eixos multiaxiais) e o modelo neural — sem nunca transferir pesos ou prompts.
- **MILK IA → MAIS:** as deliberações e logs de governação da IA são auditados pelo sistema imunitário (invariantes, falsificação, firewall epistémico).
- **MAIS → Atlas Vivo:** as correções de gap, quarentena e conformidade voltam ao acervo como novos documentos canónicos.
- Cada arquitetura mantém o seu próprio ciclo de vida, versionamento e licenças; a retroalimentação dá-se por **interfaces explícitas** (documentos, manifests, relatórios), nunca por partilha de motores internos.

## 2. Complexidade preservada (sem achatamento)

Cada separação mantém as suas dimensões próprias, documentadas nos relatórios v5/v6 e no delta CANooDlE:

- **Atlas Vivo MILK:** camadas semânticas (existencial, territorial, humana, cultural…), eixos multiaxiais (humana, social, legal, jurídica, cultural, territorial, existencial, administrativa, económica, ambiental, tecnológica), cobertura territorial 307/307 concelhos, gazetteer 3.092 freguesias, camadas EIF (organizacional, técnica, governance, legal, semântica).
- **MILK IA:** camadas do motor cognitivo, rede relacional (nós/arestas/depth profiles), especializações neurais — **internos não publicados** (ver §4).
- **MAIS:** invariantes constitucionais, rede micelial (camadas e tipos de relação), gramática sistémica, testes de falsificação e firewall epistémico — **internos não publicados** (ver §4).

## 3. Varredura Codeberg (2026-12-07, API pública, sem credenciais)

API: `https://codeberg.org/api/v1/users/{user}/repos` para `milkivc` e `associacaomilk`.
Resultado: 6 repos em `milkivc`, 8 repos em `associacaomilk` (listados na tabela acima).
`associacaomilk/atlas-vivo-milk` ramo `main` em `4b1476ab09` — sincronizado com o canónico local (regra dos 3 lugares). Ramos `work/*` e `historico/*` preservados sem alteração.

## 4. Proteção da propriedade intelectual (cláusula vinculativa)

- **Não publicar:** motores, pesos, hiperparâmetros, prompts, invariantes internos, regras do sistema imunitário, chaves, credenciais, dados pessoais.
- **Publicar apenas:** arquitetura de alto nível (este documento), relatórios de arquitetura, manifests públicos, documentação técnica e legal, licenças.
- O acervo arquitetónico sensível deve ir para repositório **privado** (`MILK_ACERVO_ARQUITETONICO_PRIVADO`, ainda por criar), nunca para repos públicos.
- Todo o conteúdo público segue EUPL-1.2 (ver `associacaomilk/associacaomilk`); o canónico local mantém `LICENSE`, `DATA_LICENSE`, `INTELLECTUAL_PROPERTY_NOTICE.md`.

## 5. Conformidades (interoperabilidade e financiabilidade)

- **AI Act (UE 2024/1689):** classificação de risco por documento (mínimo/limitado/elevado), documentação técnica em `docs/legal/documentacao-tecnica-ai-act.md`; sistema de IA de alto risco tratado como tal.
- **RGPD:** consentimentos `por_validar`/`nao_aplicavel`, dados pessoais fora do versionamento (cofre `.browser_privado/` no `.gitignore`), visibility `restrita` por omissão.
- **Cibersegurança/governança:** guardas do repositório (MILK IP GUARD, MILK SOVEREIGN GATE), sem segredos em texto plano, workflows de credenciais opacas arquivados fora de produção.
- **Interoperabilidade (EIF):** 5 camadas; exportação NGSI-LD (`src/milk_ai/export_ngsi.py`); gazetteer CAOP2025 com dtmnfr + NUTS3.
- **Financiabilidade:** Zenodo (`.zenodo.json`, DOI via workflow), ORCID (autor 0009-0004-9132-2925), `CITATION.cff`, `codemeta.json` (a criar), metadados Dublin Core no acervo.

---
*Documento canónico da consolidação arquitetónica. Alterações exigem os 3 lugares com SHA256 coincidente e autorização do autor.*
