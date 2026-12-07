> **INCORPORADO NO DOCUMENTO MESTRE** — "MILK — Continuidade da consolidação arquitetónica | 2026-12-07" (Drive + G:\MILK_ARCHITECTURE_MIRROR).

# LOTE 002 COMPLETO + TREINO NEURAL REAL (07/12/2026)
**Autor:** Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)

## 1. Download multimodal — 10/10 PDFs completos
Texto integral extraído (pdftotext) de: milk_nome, checklist_infraestrutura, breve_historico, historico_descritivo, logo, MANIFESTO, quem_somos, workshops, proposta_Luneta_dos_Quarteis, AtlasAssetsFix. (20 imagens MILK/Atlas listadas como nós de metadados no hipergrafo.) Ficheiros em `~/.vibe/lote002_*.pdf|.txt`.

## 2. Treino neural real (scikit-learn MLPClassifier — rede neural com backpropagation)
Script: `treino_milk_lote002.py` | Modelo: `models/mlp_lote002/mlp_lote002.joblib` | Relatório: `models/mlp_lote002/relatorio_treino.json`
- Docs treinados: 3.997 (de 12.382 no corpus) | Features TF-IDF: 20.000 (uni+bigramas) | Classes (document_type): 23
- Resultado: **accuracy 0.7662 | f1_macro 0.2913 (desbalanceamento de classes) | loss final 0.0959 | 15 iterações | 68 s**
- Camadas ocultas: 256→128, early stopping, Adam (lr 0.001)

## 3. Próximo ciclo de treino (ganho real)
Re-treinar com os chunks novos do LOTE 002 (texto dos 10 PDFs) incorporados como classes/amostras adicionais; objetivo: subir f1_macro e cobrir os novos tipos documentais multimodais.
