#!/usr/bin/env python
"""MILK IA — LOTE 004: re-treino com sample_weight (1/freq por classe) para subir f1_macro.
Autor: Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer). 2026-12-07."""
import json, os, glob, time, random
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import LabelEncoder
import joblib

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "corpus", "documents")
PDFS = os.path.expanduser("~/.vibe")
OUT = os.path.join(BASE, "models", "mlp_lote004")
os.makedirs(OUT, exist_ok=True)

random.seed(42)
files = sorted(glob.glob(os.path.join(DOCS, "*.json")))
random.shuffle(files); files = files[:8000]
texts, labels = [], []
for f in files:
    try:
        d = json.load(open(f, encoding="utf-8"))
        t = (d.get("text") or "").strip()
        lab = (d.get("metadata") or {}).get("document_type") or "desconhecido"
        if t: texts.append(t[:4000]); labels.append(lab)
    except Exception: pass

pdf_labels = {"milk_nome":"identidade_institucional","checklist":"infraestrutura_digital",
    "breve":"historia_institucional","historico":"historia_institucional","logo":"identidade_visual",
    "manifesto":"manifesto","quem_somos":"apresentacao_institucional","workshops":"atividades_formativas",
    "proposta":"proposta_projeto","assetsfix":"assets_tecnicos"}
for tag, lab in pdf_labels.items():
    p = os.path.join(PDFS, f"lote002_{tag}.txt")
    if os.path.exists(p):
        t = open(p, encoding="utf-8", errors="ignore").read().strip()
        if t: texts.append(t[:4000]); labels.append(lab)
print(f"amostras: {len(texts)}", flush=True)

le = LabelEncoder(); y = le.fit_transform(labels)
cnt = Counter(y); keep = {c for c, n in cnt.items() if n >= 2}
texts = [t for t, yy in zip(texts, y) if yy in keep]; y = np.array([yy for yy in y if yy in keep])

Xtr, Xte, ytr, yte = train_test_split(texts, y, test_size=0.2, random_state=42, stratify=y)
vec = TfidfVectorizer(max_features=40000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
Xtr = vec.fit_transform(Xtr); Xte = vec.transform(Xte)

# sample_weight inverso da frequencia -> classes raras pesam mais
freq = Counter(ytr); wmap = {c: len(ytr) / (len(freq) * n) for c, n in freq.items()}
sw = np.array([wmap[c] for c in ytr])
print(f"features: {Xtr.shape[1]} | classes: {len(freq)}", flush=True)

t0 = time.time()
mlp = MLPClassifier(hidden_layer_sizes=(512, 256, 128), max_iter=30, early_stopping=True,
                    learning_rate_init=0.001, random_state=42, verbose=True)
mlp.fit(Xtr, ytr, sample_weight=sw)
dur = time.time() - t0
pred = mlp.predict(Xte)
acc = accuracy_score(yte, pred); f1 = f1_score(yte, pred, average="macro")
print(f"treino {dur:.1f}s | acc={acc:.4f} | f1_macro={f1:.4f}", flush=True)

joblib.dump({"model": mlp, "vectorizer": vec, "labels": le.classes_.tolist()},
            os.path.join(OUT, "mlp_lote004.joblib"))
report = {"data": "2026-12-07", "amostras": len(texts), "features": int(Xtr.shape[1]),
          "classes": len(freq), "acc": round(acc, 4), "f1_macro": round(f1, 4),
          "duracao_s": round(dur, 1), "iteracoes": int(mlp.n_iter_), "loss_final": float(mlp.loss_),
          "sample_weight": "1/freq por classe",
          "vs_lote003": {"acc": 0.8863, "f1_macro": 0.2523}}
json.dump(report, open(os.path.join(OUT, "relatorio_treino.json"), "w"), ensure_ascii=False, indent=1)
print("RELATORIO:", json.dumps(report), flush=True)
