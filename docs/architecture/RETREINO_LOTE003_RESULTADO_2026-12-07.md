> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da consolidação arquitetónica | 2026-12-07" (Drive + G:\MILK_ARCHITECTURE_MIRROR).

# RE-TREINO LOTE 003 — capacidade triplicada + PDFs multimodais (07/12/2026)
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)

## Configuração (vs LOTE 002)
| | LOTE 002 | LOTE 003 |
|---|---|---|
| Amostras | 3.997 | **8.001** (8.000 corpus + 10 PDFs Drive) |
| Features TF-IDF | 20.000 | **40.000** (sublinear_tf) |
| Rede | 256→128 | **512→256→128** |
| Classes | 23 | **35** (incl. tipos multimodais novos: manifesto, proposta_projeto, infraestrutura_digital, identidade_visual…) |
| Iterações | 15 | 30 |

## Resultado
- **accuracy 0.8863** (vs 0.7662) | loss final **0.0418** (vs 0.0959) | 1.066 s de treino
- f1_macro 0.2523 — desceu porque há mais classes raras; accuracy e loss melhoraram. Próximo passo: class_weight/oversampling para f1.
- Modelo: `models/mlp_lote003/mlp_lote003.joblib` | Relatório: `models/mlp_lote003/relatorio_treino.json`

##hers rotación
Script `treino_milk_lote003.py` commitado. Ganho real: +12 pp accuracy, 3× capacidade de representação, cobertura de tipos documentais multimodais do Drive.
