> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da consolidação arquitetónica | 2026-12-07" (Drive + G:\MILK_ARCHITECTURE_MIRROR).

# FORJA CANÓNICA & IDENTIFICADORES PERSISTENTES — MILK (07/12/2026)
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)

## 1. Forja canónica
- **Codeberg (`codeberg.org/associacaomilk` + `milkivc`)**: casa soberana; sync via workflow GitHub `mirror-to-codeberg.yml` (secret `CODEBERG_TOKEN`, servidor-side). Codeberg main precisa de dispatch manual (atrasado em 4b1476a; GitHub master em b32ca9d).
- **GitHub (`Associacao-Milk`, 8 repos públicos)**: fonte de verdade para CI/docs; app MistralAI instalada na org com "Todos os repositórios" (privados ainda não visíveis via API — a instalar/confirmar acesso).
- **Acervo privado** `MILK_ACERVO_ARQUITETONICO_PRIVADO` (Codeberg): motores/núcleos — nunca público.

## 2. Identificadores persistentes — estado real verificado hoje
| Identificador | Valor | Estado |
|---|---|---|
| ORCID Eduardo Mauer | 0009-0007-6892-6570 | ✅ validado (README atlas-vivo-milk, modulo-05) |
| ORCID Nuno A | 0009-0009-1781-4020 | ✅ validado (separação autoral preservada) |
| ROR Associação MILK | https://ror.org/05ma71t58 | ✅ declarado (modulo-05) |
| Zenodo software | `atlas-vivo-milk/.zenodo.json` (EUPL-1.2, v1.0.0, access open) | ✅ metadados prontos; DOI só após depósito real |
| Zenodo publicação | `atlas-docs/.zenodo.json` | ✅ metadados prontos |
| Zenodo dataset | `atlas-datasets/.zenodo.json` + `codemeta.json` | ✅ metadados prontos |
| CITATION.cff | atlas-vivo-milk, milkivc(org) | ✅ presentes |
| SWHID / Software Heritage | `modulo-05-ecossistema-cientifico/00-INDEX.md` declara integração SWH; **ficheiros de mapeamento (swhid-mapping.json, swh-mapping.json) ainda não existem** | ⚠️ pendente — SWHID real só após arquivamento em archive.softwareheritage.org |
| DOI Zenodo | `zenodo-doi-mapping.json` planeado, não existe; **nenhum DOI emitido** | ⚠️ pendente de depósito |

## 3. Regra de ouro (já no módulo 05)
Nunca afirmar DOI, SWHID, afiliação, parceria ou publicação **sem evidência real**. O índice do módulo 05 lista a estrutura completa (ORCID/DOI/DataCite/ROR/SWHID/Crossref + Zenodo/SWH/Codeberg + universidades + financiabilidade), mas só `00-INDEX.md` existe — o resto é estrutura planeada.

## 4. Próximos passos executáveis
1. Dispatch do workflow de mirror → Codeberg main atualizado.
2. Arquivar repos no Software Heritage (API pública) e registar os SWHIDs reais em `swhid-mapping.json`.
3. Depositar em Zenodo (software/docs/dataset) e registar os DOIs reais em `zenodo-doi-mapping.json`.
4. Popular o módulo 05 com os ficheiros declarados no índice.
