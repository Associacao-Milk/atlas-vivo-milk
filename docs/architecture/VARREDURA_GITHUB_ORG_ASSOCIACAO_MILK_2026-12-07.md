> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da consolidação arquitetónica | 2026-12-07" (Drive + G:\MILK_ARCHITECTURE_MIRROR).

# VARREDURA GITHUB — ORGANIZAÇÃO `Associacao-Milk` (07/12/2026)
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)

## Acesso verificado (conector GitHub App "MistralAI", conta nunofilipearaujo-crypto)
- Org `Associacao-Milk`: 8 repos **públicos** acessíveis (leitura OK, branches OK).
- Repos **privados da org: 0 visíveis** — a app ainda não tem instalação ativa na org com acesso a privados (ver passo pendente abaixo).
- Conta pessoal `milkivc`: 1 repo público (`milk-porta-de-prova`, vazio); instalação pessoal com "todos os repositórios" + escrita.

## Inventário dos 8 repos públicos da org
| Repo | Conteúdo relevante para a arquitetura |
|---|---|
| `atlas-vivo-milk` (master, HEAD 2d29d5e) | nucleus canónico: GOVERNANCE, COMPLIANCE, MANIFESTO_PROVENIENCIA, COBERTURA_TERRITORIAL_308, ESCRUTINIO_TERRITORIAL.json, runtime graph M07–M14, resultados cognitivos, workflows (mirror Codeberg), docs/architecture |
| `milkivc` (org) | MANIFESTO_FUNDACIONAL_MILK.md, ODE_AO_HUMANO_O_ESPANTO.md, CITATION.cff |
| `associacaomilk` | MANIFESTO.md, LICENSE, README (espelho público da casa Codeberg) |
| `atlas-docs` | docs técnicas, ATLAS_CONSOLE_WEB.html, .zenodo.json |
| `folclore-vivo-metodologia` | metodologia de pesquisa (GOVERNANCE, NOTICE, CITATION) |
| `catalogo-operacional-milk` | diretórios 01-performativo … 05-infraestrutura |
| `site-institucional` | site (EUPL-1.2), AUDITORIA.md, DADOS_ABERTOS_PT.md, LLANSOL.md |
| `atlas-datasets` | ATLAS_CONSOLE (bat/ps1/sh/web), docs, legal, dados, ops, scripts, token-config, modulo-05-ecossistema-cientifico |

## Pendências
1. Instalação da app MistralAI na org `Associacao-Milk` com "All repositories" (inclui privados) — após isso re-varrer `private:true`.
2. Dispatch manual do workflow `mirror-to-codeberg.yml` (Codeberg main preso em 4b1476a; GitHub master em 2d29d5e).
3. Codeberg privado (`associacaomilk/MILK_ACERVO_ARQUITETONICO_PRIVADO`) continua inacessível publicamente — sync via secret `CODEBERG_TOKEN` no workflow.
