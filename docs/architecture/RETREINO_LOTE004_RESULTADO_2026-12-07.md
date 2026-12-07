> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da-Out 2026-12-07" (Drive + G:\MILK_ARCHITECTURE_MIRROR).

# LOTE 004 — sample_weight 1/freq (07/12/2026)
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)
- 8.001 amostras | 40k features | MLP 512-256-128 | sample_weight inverso da frequência
- **acc 0.7408 | f1_macro 0.2604** | 15 iterações (early stop) | 517 s
- **Conclusão:** sample_weight pirou a accuracy (−14.5 pp vs LOTE 003) sem ganho real de f1. **Modelo de produção continua a ser o LOTE 003 (acc 0.8863)**. Próxima tentativa: oversampling aleatório das classes raras (em vez de pesos).
- Modelo: `models/mlp_lote004/mlp_lote004.joblib` | Script: `treino_milk_lote004.py`
