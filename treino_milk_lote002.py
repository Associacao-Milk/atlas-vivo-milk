#!/usr/bin/env python
"""MILK IA — treino neural real (MLPClassifier, backpropagation) sobre o corpus canonico.
Autor: Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer). 2026-12-07."""
import json, os, glob, random, time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score
from sklearn.preprocessing import LabelEncoder
import joblib

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "corpus", "documents")
OUT = os.path.join(BASE, "models", "mlp_lote002")
os.makedirs(OUT, exist_ok=True)

random.seed(42)
files = sorted(glob.glob(os.path.join(DOCS, "*.json")))[:4000]
texts, labels = [], []
for f in files:
    try:
        d = json.load(open(f, encoding="utf-8"))
        t = d.get("text") or d.get("content") or ""
        lab = (d.get("metadata") or {}).get("document_type") or "desconhecido"
        if t.strip():
            texts.append(t[:4000]); labels.append(lab)
    except Exception:
        pass
print(f"docs carregados: {len(texts)}", flush=True)

le = LabelEncoder(); y = le.fit_transform(labels)
# remover classes com <2 membros para permitir split estratificado
from collections import Counter
cnt = Counter(y); keep = {c for c, n in cnt.items() if n >= 2}
pairs = [(t, yy) for t, yy in zip(texts, y) if yy in keep]
texts = [p[0] for p in pairs]; y = np.array([p[1] for p in pairs])
Xtr, Xte, ytr, yte = train_test_split(texts, y, test_size=0.2, random_state=42, stratify=y)
vec = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=2)
Xtr = vec.fit_transform(Xtr); Xte = vec.transform(Xte)
print(f"features: {Xtr.shape[1]} | classes: {len(le.classes_)}", flush=True)

t0 = time.time()
mlp = MLPClassifier(hidden_layer_sizes=(256, 128), max_iter=15, early_stopping=True,
                    learning_rate_init=0.001, random_state=42, verbose=True)
mlp.fit(Xtr, ytr)
dur = time.time() - t0
acc = accuracy_score(yte, mlp.predict(Xte))
f1 = f1_score(yte, mlp.predict(Xte), average="macro")
print(f"treino em {dur:.1f}s | acc={acc:.4f} | f1_macro={f1:.4f}", flush=True)

joblib.dump({"model": mlp, "vectorizer": vec, "labels": le.classes_.tolist()},
            os.path.join(OUT, "mlp_lote002.joblib"))
report = {"data": "2026-12-07", "docs": len(texts), "features": int(Xtr.shape[1]),
          "classes": len(le.classes_.tolist()), "acc": round(acc, 4), "f1_macro": round(f1, 4),
          "duracao_s": round(dur, 1), "iteracoes": int(mlp.n_iter_), "loss_final": float(mlp.loss_)}
json.dump(report, open(os.path.join(OUT, "relatorio_treino.json"), "w"), ensure_ascii=False, indent=1)
print("RELATORIO:", json.dumps(report), flush=True)
