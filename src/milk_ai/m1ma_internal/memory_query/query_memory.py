from __future__ import annotations
import argparse, json, math, re, sqlite3
from pathlib import Path

def connect(root:Path):
    p=root/'memory'/'M1MA_MEMORY_WAVE2.sqlite3'
    if not p.is_file(): raise SystemExit(f'Memory DB not found: {p}')
    con=sqlite3.connect(str(p)); con.row_factory=sqlite3.Row; return con

def search(con,q,k=8):
    q=' '.join(re.findall(r'[\wÀ-ÿ-]+',q,flags=re.UNICODE))
    seeds=[]
    try:
        toks=[t for t in q.split() if len(t)>1]
        q_and=' AND '.join(toks)
        rows=con.execute('SELECT chunk_id, bm25(chunks_fts) AS score FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY score LIMIT ?', (q_and,k)).fetchall() if toks else []
        if not rows and toks:
            q_or=' OR '.join(toks)
            rows=con.execute('SELECT chunk_id, bm25(chunks_fts) AS score FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY score LIMIT ?', (q_or,k)).fetchall()
        seeds=[r['chunk_id'] for r in rows]
    except sqlite3.OperationalError:
        toks=[t.lower() for t in q.split() if len(t)>2]
        if toks:
            where=' OR '.join(['lower(text) LIKE ?']*len(toks)); vals=[f'%{t}%' for t in toks]
            rows=con.execute(f'SELECT chunk_id FROM chunks WHERE {where} LIMIT ?', (*vals,k)).fetchall(); seeds=[r['chunk_id'] for r in rows]
    if not seeds: return []
    # Lightweight personalized propagation on typed relation graph.
    score={s:1.0/len(seeds) for s in seeds}; alpha=.85
    for _ in range(8):
        nxt={s:(1-alpha)/len(seeds) for s in seeds}
        for node,val in list(score.items()):
            edges=con.execute("SELECT target,weight FROM relations WHERE source=? AND target LIKE 'chunk:%'",(node,)).fetchall()
            z=sum(float(e['weight']) for e in edges) or 1.0
            for e in edges: nxt[e['target']]=nxt.get(e['target'],0.0)+alpha*val*float(e['weight'])/z
        score=nxt
    ranked=sorted(score.items(),key=lambda x:x[1],reverse=True)[:k]
    out=[]
    for cid,s in ranked:
        r=con.execute('SELECT chunk_id,source_ids,heading,text,concept_ids FROM chunks WHERE chunk_id=?',(cid,)).fetchone()
        if r: out.append({'chunk_id':cid,'score':round(s,6),'source_ids':json.loads(r['source_ids']),'heading':r['heading'],'concept_ids':json.loads(r['concept_ids']),'text':r['text'][:500]})
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('query'); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('-k',type=int,default=8); a=ap.parse_args()
    con=connect(Path(a.root)); print(json.dumps(search(con,a.query,a.k),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
