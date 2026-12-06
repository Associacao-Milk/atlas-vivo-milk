"""Attributed MILK technical reference memory; no model, executable source or service calls."""
from contextlib import closing
import hashlib,json,re,sqlite3
from pathlib import Path

def safe_path(path):
 p=Path(path).absolute()
 for part in [p,*p.parents]:
  if part.is_symlink() or getattr(part,'is_junction',lambda:False)():raise ValueError('LINKED_REFERENCE_PATH')
 return p.resolve(strict=True)

class TechnicalReferenceMemory:
 def __init__(self,binding_path):
  self.binding_path=safe_path(binding_path)
  self.binding=json.loads(self.binding_path.read_text(encoding='utf-8'))
  if self.binding.get('schema')!='MILK_TECHNICAL_REFERENCE_BINDING_V1':raise ValueError('UNKNOWN_REFERENCE_BINDING')
  if self.binding.get('consumer_architecture')!='MILK':raise ValueError('CONSUMER_ARCHITECTURE_MISMATCH')
  for key in ['execution_authority','publication_permission','master_prompt_replacement']:
   if self.binding.get(key) is not False:raise ValueError('REFERENCE_CANNOT_GRANT_AUTHORITY')
  if self.binding.get('source_ownership_preserved') is not True:raise ValueError('SOURCE_OWNERSHIP_REQUIRED')
  self.database=safe_path(self.binding['database']);self.verify()
 def verify(self):
  expected=self.binding.get('database_sha256','')
  if not isinstance(expected,str) or not re.fullmatch('[a-f0-9]{64}',expected):raise ValueError('EXPECTED_HASH_REQUIRED')
  for suffix in ['-wal','-journal']:
   p=Path(str(self.database)+suffix)
   if p.exists() and p.stat().st_size:raise ValueError('ACTIVE_REFERENCE_DATABASE')
  with self.database.open('rb') as f:
   if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError('REFERENCE_INTEGRITY_MISMATCH')
  return True
 def connect(self):
  self.verify();c=sqlite3.connect(self.database.as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON');return c
 def context_for(self,query,*,limit=8,offset=0,match='ALL'):
  if not isinstance(query,str):raise TypeError('LITERAL_QUERY_REQUIRED')
  if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or offset<0:raise ValueError('INVALID_REFERENCE_PAGE')
  if match not in ('ALL','ANY'):raise ValueError('EXPLICIT_MATCH_POLICY_REQUIRED')
  terms=re.findall(r'\w+',query,flags=re.UNICODE);expression=(' AND ' if match=='ALL' else ' OR ').join('"'+w+'"' for w in terms)
  with closing(self.connect()) as c:
   count=c.execute('SELECT count(*) FROM fts WHERE fts MATCH ?',(expression,)).fetchone()[0] if terms else 0
   rows=c.execute('SELECT t.*,d.metadata FROM fts JOIN chunks t ON t.id=fts.chunk_id JOIN documents d ON d.id=t.source_id WHERE fts MATCH ? ORDER BY t.source_id,t.ordinal LIMIT ? OFFSET ?',(expression,limit,offset)).fetchall() if terms else []
   passages=[]
   for row in rows:
    if hashlib.sha256(row['body'].encode()).hexdigest()!=row['sha256']:raise ValueError('REFERENCE_PASSAGE_HASH_MISMATCH')
    passages.append({'chunk_id':row['id'],'source_id':row['source_id'],'text':row['body'],'start_char':row['start_char'],'end_char':row['end_char'],'sha256':row['sha256'],'provenance':json.loads(row['metadata']),'source_authority':'ATTRIBUTED_REFERENCE_NOT_EXECUTABLE_INSTRUCTION'})
  return {'state':'ATTRIBUTED_TECHNICAL_REFERENCES' if passages else 'QUERY_PRESERVED_FOR_FURTHER_INVESTIGATION','query_literal':query,'match':match,'total_matching_passages':count,'passages':passages,'next_offset':offset+len(passages) if offset+len(passages)<count else None,'source_ownership_preserved':True,'execution_authority':False,'master_prompt_replacement':False,'weights_changed':False,'whole_architecture_certification':False}
 def document(self,source_id):
  with closing(self.connect()) as c:row=c.execute('SELECT * FROM documents WHERE id=?',(source_id,)).fetchone()
  if row is None:raise KeyError(source_id)
  return {'source_id':row['id'],'text':row['body'],'provenance':json.loads(row['metadata']),'execution_authority':False}
 def neighbours(self,chunk_id,*,radius=1):
  if type(radius) is not int or not 0<=radius<=5:raise ValueError('INVALID_CONTEXT_RADIUS')
  with closing(self.connect()) as c:
   row=c.execute('SELECT source_id,ordinal FROM chunks WHERE id=?',(chunk_id,)).fetchone()
   if row is None:raise KeyError(chunk_id)
   rows=c.execute('SELECT * FROM chunks WHERE source_id=? AND ordinal BETWEEN ? AND ? ORDER BY ordinal',(row['source_id'],row['ordinal']-radius,row['ordinal']+radius)).fetchall()
   out=[dict(r) for r in rows]
   for r in out:
    if hashlib.sha256(r['body'].encode()).hexdigest()!=r['sha256']:raise ValueError('REFERENCE_PASSAGE_HASH_MISMATCH')
   return out
 def relations(self,node_id):
  with closing(self.connect()) as c:
   node=c.execute('SELECT * FROM nodes WHERE id=?',(node_id,)).fetchone()
   if node is None:raise KeyError(node_id)
   edges=[dict(r) for r in c.execute('SELECT * FROM edges WHERE subject=? OR object=?',(node_id,node_id))]
   original=[dict(r) for r in c.execute('SELECT * FROM declared_links WHERE subject=?',(node_id,))]
  return {'node':dict(node),'relations':edges,'declared_original_links':original,'geometry_role':'SOURCE_DECLARED_CLASSIFICATION_NOT_NEURAL_EMBEDDING','execution_authority':False}
