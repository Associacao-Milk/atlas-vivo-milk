from dataclasses import dataclass
from pathlib import Path
import json,re,sqlite3
from .contracts import Evidence
from .utils import tokens,norm
@dataclass(frozen=True)
class _Chunk:
    chunk_id:str; source_id:str; text:str; operators:tuple[str,...]
class ReadOnlyCorpus:
    def __init__(self,roots=None): self.roots=[Path(x) for x in (roots or [])]; self._chunks=None
    def _load(self):
        if self._chunks is not None:return self._chunks
        rows=[];seen=set()
        for root in self.roots:
            if not root.exists():continue
            for dbp in sorted(root.rglob("*.sqlite3")):
                try:
                    con=sqlite3.connect("file:"+dbp.as_posix()+"?mode=ro",uri=True)
                    cols={r[1] for r in con.execute("pragma table_info(chunks)").fetchall()}
                    if not {"chunk_id","source_id","text"}.issubset(cols):con.close();continue
                    if "operators_json" in cols:
                        it=con.execute("select chunk_id,source_id,text,operators_json from chunks")
                        for cid,sid,text,oj in it:
                            key=(str(cid),str(sid),str(text))
                            if key in seen:continue
                            seen.add(key)
                            try:ops=tuple(json.loads(oj or "[]"))
                            except Exception:ops=()
                            rows.append(_Chunk(str(cid),str(sid),str(text),ops))
                    else:
                        for cid,sid,text in con.execute("select chunk_id,source_id,text from chunks"):
                            key=(str(cid),str(sid),str(text))
                            if key in seen:continue
                            seen.add(key);rows.append(_Chunk(str(cid),str(sid),str(text),()))
                    con.close()
                except Exception:continue
        self._chunks=rows;return rows
    def size(self):return len(self._load())
    def retrieve(self,query,k=8):
        q=set(tokens(query))
        if not q:return []
        scored=[]
        for c in self._load():
            ts=set(tokens(c.text));overlap=q&ts
            if not overlap:continue
            score=(2.0*len(overlap)/(len(q)+1.0))+(len(overlap)/(len(ts)+8.0))
            if norm(query) in norm(c.text):score+=1.0
            scored.append((score,c))
        scored.sort(key=lambda x:(-x[0],x[1].chunk_id))
        return [Evidence(f"{c.source_id}:{c.chunk_id}",re.sub(r"\s+"," ",c.text).strip()[:420],round(float(s),6),c.operators) for s,c in scored[:k]]
