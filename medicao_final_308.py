#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Medicao final da cobertura territorial: le a cauda de cada doc (campo municipality)."""
import json, glob, os, re, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
PAD = re.compile(r'"(?:municipality|municipio)"\s*:\s*"([^"]+)"')
det = set()
files = glob.glob(os.path.join(ROOT, 'corpus', 'documents', '*.json'))
for i, f in enumerate(files):
    try:
        size = os.path.getsize(f)
        with open(f, encoding='utf-8', errors='replace') as fh:
            if size > 1_500_000:
                fh.seek(size - 1_500_000)
            raw = fh.read()
    except Exception:
        continue
    for m in PAD.findall(raw):
        if m and m != 'null':
            det.add(m)
    if i % 2000 == 0:
        print(f'  {i}/{len(files)} ficheiros | detetados: {len(det)}', flush=True)

gaz = json.load(open(os.path.join(ROOT, 'gazetteer_pt.json'), encoding='utf-8'))
todos = set()
for dist, dv in gaz['distritos'].items():
    for c in (dv.get('concelhos') or {}):
        todos.add(c)
cob = todos & det
fal = sorted(todos - det)
rel = {
    'medido_em': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'concelhos_gazetteer': len(todos),
    'detetados_no_corpus': len(det),
    'cobertos': len(cob),
    'cobertura_pct': round(100.0 * len(cob) / len(todos), 2),
    'faltam': fal,
}
json.dump(rel, open(os.path.join(ROOT, 'MEDICAO_FINAL_308.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'RESULTADO: {len(cob)}/{len(todos)} ({rel["cobertura_pct"]}%) | faltam: {len(fal)}', flush=True)
