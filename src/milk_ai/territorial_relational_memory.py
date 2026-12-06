"""MILK — Territorial Relational Memory MAX."""
from __future__ import annotations
import json, re, unicodedata
from pathlib import Path

class TerritorialRelationalMemory:
    marker = "TERRITORIAL_RELATIONAL_MEMORY_MAX_V1"
    def __init__(self, root: Path):
        self.root=Path(root)
        self.base=self.root/"biblioteca"/"territorio_vivo"/"memoria_relacional"
        self.nodes_path=self.base/"graph"/"HYPERGRAPH_NODES.jsonl"
        self.edges_path=self.base/"graph"/"HYPERGRAPH_EDGES.jsonl"
        self.contacts_path=self.root/"state"/"territory_private"/"relational_memory"/"CONTACT_RECORDS.jsonl"
        self.hypertext_path=self.root/"state"/"territory_private"/"relational_memory"/"HYPERTEXT_RECORDS.jsonl"
        self.coverage=json.loads((self.base/"canonical"/"RELATIONAL_COVERAGE.json").read_text(encoding="utf-8-sig"))
        self._nodes=self._read_jsonl(self.nodes_path); self._edges=self._read_jsonl(self.edges_path)
        self._contacts=None; self._hypertext=None
        self.last_registration={"hypergraph_found":False,"nodes_registered":0,"edges_registered":0}
    @staticmethod
    def _read_jsonl(path):
        out=[]
        with Path(path).open("r",encoding="utf-8-sig") as f:
            for line in f:
                line=line.strip()
                if line: out.append(json.loads(line))
        return out
    @staticmethod
    def _norm(v):
        s=unicodedata.normalize("NFKD",str(v or "").casefold())
        return "".join(c for c in s if not unicodedata.combining(c))
    @classmethod
    def _tokens(cls,v): return {t for t in re.findall(r"[a-z0-9]+",cls._norm(v)) if len(t)>=3}
    def stats(self):
        m=self.coverage["memory"]
        return {"nodes":len(self._nodes),"edges":len(self._edges),**m,"automatic_outreach":False,"automatic_learning":False}
    def _find_hypergraph(self,root_obj):
        seen=set(); queue=[(root_obj,0)]
        while queue:
            obj,depth=queue.pop(0)
            if id(obj) in seen: continue
            seen.add(id(obj))
            if hasattr(obj,"add_node") and hasattr(obj,"add_edge") and hasattr(obj,"_nodes") and hasattr(obj,"_edges"): return obj
            if depth>=4: continue
            try: attrs=vars(obj)
            except Exception: attrs={}
            for name,value in attrs.items():
                if name.startswith("__") or value is None or isinstance(value,(str,bytes,int,float,bool,Path,list,tuple,set,dict)): continue
                queue.append((value,depth+1))
        return None
    def register_with_runtime(self,runtime):
        graph=self._find_hypergraph(runtime)
        if graph is None: return self.last_registration
        from .hypergraph import HyperNode, HyperEdge
        for x in self._nodes:
            graph.add_node(HyperNode(id=x["id"],type=x["type"],label=x.get("label",""),modality=x.get("modality","text"),
                source_pointer=x.get("source_pointer",""),evidence_pointer=x.get("evidence_pointer",""),provenance=x.get("provenance",""),
                validation_state=x.get("validation_state","validated"),confidence=float(x.get("confidence",.95)),
                temporal_state=x.get("temporal_state","present"),metadata=x.get("metadata",{})))
        for x in self._edges:
            graph.add_edge(HyperEdge(id=x["id"],source=x["source"],edge_type=x["edge_type"],target=x["target"],
                confidence=float(x.get("confidence",.95)),provenance=x.get("provenance",""),source_ref=x.get("source_ref",""),
                evidence=x.get("evidence",""),validation_state=x.get("validation_state","validated"),metadata=x.get("metadata",{})))
        self.last_registration={"hypergraph_found":True,"nodes_registered":len(self._nodes),"edges_registered":len(self._edges)}
        return self.last_registration
    def context_for(self,question,limit=12):
        q=self._tokens(question); ranked=[]
        for n in self._nodes:
            m=n.get("metadata",{})
            toks=self._tokens(" ".join([str(n.get("label","")),str(m.get("municipality","")),str(m.get("parish","")),
                                        str(m.get("organizer_type","")),str(m.get("institution_type","")),str(m.get("event_kind",""))]))
            ov=len(q&toks)
            if ov: ranked.append((ov,n))
        ranked.sort(key=lambda x:(-x[0],x[1]["id"]))
        matches=[]
        for _,n in ranked[:limit]:
            m=n.get("metadata",{})
            matches.append({"id":n["id"],"type":n["type"],"label":n.get("label"),"source_pointer":n.get("source_pointer"),
                "municipality":m.get("municipality"),"parish":m.get("parish"),"organizer_type":m.get("organizer_type"),
                "institution_type":m.get("institution_type"),"has_site":bool(m.get("has_site") or m.get("has_festival_website") or m.get("has_source_site")),
                "has_facebook":bool(m.get("has_facebook")),"has_instagram":bool(m.get("has_instagram")),
                "has_contact_channel":bool(m.get("has_email") or m.get("has_phone") or m.get("has_public_email") or m.get("has_organizer_contact"))})
        return {"schema":"milk.territorial.relational.context.v1","matches":matches,"restricted_contacts_exposed":False,
                "exact_geometry_exposed":False,"field_provenance_available":True,"hypergraph_registration":self.last_registration}
    def _load_restricted(self):
        if self._contacts is None: self._contacts=self._read_jsonl(self.contacts_path)
        if self._hypertext is None: self._hypertext=self._read_jsonl(self.hypertext_path)
    def governed_lookup(self,entity_id,*,purpose,human_authorized):
        if not human_authorized or not str(purpose or "").strip():
            return {"status":"DENY","reason":"human_authorization_and_purpose_required","entity_id":entity_id}
        self._load_restricted()
        return {"status":"AUTHORIZED_INTERNAL_LOOKUP","entity_id":entity_id,"purpose":purpose,
                "contacts":[x for x in self._contacts if x.get("entity_id")==entity_id],
                "hypertext":[x for x in self._hypertext if x.get("entity_id")==entity_id],
                "automatic_outreach":False,"publication_authorized":False}
