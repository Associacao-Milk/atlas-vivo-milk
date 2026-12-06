"""Explicit read-only MAIS documentary library. Contains no MILK cognitive engines."""
from contextlib import closing
import hashlib, json, re, sqlite3
from pathlib import Path

def load_memory(binding_path):
    """Read an explicit binding. Never imports the governance or cognitive runtime."""
    path=Path(binding_path)
    for part in [path,*path.parents]:
        if part.is_symlink() or getattr(part,'is_junction',lambda:False)():raise ValueError('LINKED_BINDING_PATH')
    binding=json.loads(path.read_text(encoding='utf-8'))
    if binding.get('schema')!='MAIS_DOCUMENTARY_MEMORY_BINDING_V1':raise ValueError('UNKNOWN_BINDING_SCHEMA')
    if binding.get('knowledge_access_does_not_transfer_architectural_ownership') is not True:
        raise ValueError('ARCHITECTURAL_OWNERSHIP_BOUNDARY_REQUIRED')
    if binding.get('production_authority') is not False:raise ValueError('DOCUMENTARY_LIBRARY_CANNOT_GRANT_EXECUTION_AUTHORITY')
    primary=CulturalMemory(binding['database'],binding['database_sha256'])
    extras=[CulturalMemory(x['database'],x['database_sha256']) for x in binding.get('reference_libraries',[])]
    return FederatedMemory([primary,*extras]) if extras else primary

class FederatedMemory:
    """Attributed knowledge federation. No model, authority or engine federation."""
    def __init__(self,libraries):self.libraries=tuple(libraries)

    def search(self,query,*,limit=20,offset=0,match='ALL'):
        results=[library.search(query,limit=limit,offset=offset,match=match) for library in self.libraries]
        passages=[]
        for index,result in enumerate(results):
            passages.extend(dict(row,library_index=index) for row in result['passages'])
        total=sum(r['total_matching_passages'] for r in results)
        return {'query_literal':query,'match_policy':match,'total_matching_passages':total,'passages':passages,
            'next_offset':offset+limit if any(r['next_offset'] is not None for r in results) else None,
            'pagination_scope':'PER_LIBRARY_NO_CROSS_LIBRARY_TRUTH_RANKING','library_results':results,
            'state':'DOCUMENTARY_PASSAGES_RECOVERED' if total else 'INVESTIGATION_OPEN_QUERY_PRESERVED',
            'knowledge_access_does_not_transfer_architectural_ownership':True,'production_authority':False,'publication_permission':False}

    def _library(self,index):
        if type(index) is not int or not 0<=index<len(self.libraries):
            raise ValueError('INVALID_LIBRARY_INDEX')
        return self.libraries[index]

    def context(self,chunk_id,*,library_index=0,neighbours=1):
        return self._library(library_index).context(chunk_id,neighbours=neighbours)

    def relations(self,chunk_id,*,library_index=0):
        return self._library(library_index).relations(chunk_id)

    def document(self,source_id,*,library_index=0):
        return self._library(library_index).document(source_id)

class CulturalMemory:
    def __init__(self, database, expected_sha256):
        candidate=Path(database)
        for part in [candidate,*candidate.parents]:
            if part.is_symlink() or getattr(part,'is_junction',lambda:False)():
                raise ValueError('LINKED_MEMORY_PATH')
        self.database=candidate.resolve(strict=True)
        if not self.database.is_file():raise ValueError('REGULAR_DATABASE_REQUIRED')
        if not re.fullmatch(r'[a-f0-9]{64}',expected_sha256):raise ValueError('SHA256_REQUIRED')
        self.expected_sha256=expected_sha256
        self.verify()

    def verify(self):
        with self.database.open('rb') as handle:
            actual=hashlib.file_digest(handle,'sha256').hexdigest()
        if actual!=self.expected_sha256:raise ValueError('MEMORY_INTEGRITY_MISMATCH')
        for suffix in ['-wal','-journal']:
            sidecar=Path(str(self.database)+suffix)
            if sidecar.exists() and sidecar.stat().st_size:raise ValueError('ACTIVE_DATABASE_SIDECAR')
        return True

    def _connect(self):
        self.verify()
        con=sqlite3.connect(self.database.as_uri()+'?mode=ro',uri=True)
        con.execute('PRAGMA query_only=ON')
        con.row_factory=sqlite3.Row
        return con

    def search(self,query,*,limit=20,offset=0,match='ALL'):
        if not isinstance(query,str):raise TypeError('LITERAL_QUERY_REQUIRED')
        if type(limit) is not int or not 1<=limit<=100 or type(offset) is not int or offset<0:
            raise ValueError('INVALID_PAGE')
        if match not in ['ALL','ANY']:raise ValueError('EXPLICIT_MATCH_POLICY_REQUIRED')
        terms=re.findall(r'\w+',query,flags=re.UNICODE)
        expression=(' AND ' if match=='ALL' else ' OR ').join('"'+t+'"' for t in terms)
        with closing(self._connect()) as con:
            total=con.execute('SELECT count(*) FROM chunk_fts WHERE chunk_fts MATCH ?',(expression,)).fetchone()[0] if terms else 0
            rows=con.execute('''SELECT c.*,bm25(chunk_fts) AS retrieval_rank FROM chunk_fts
                JOIN chunks c ON c.id=chunk_fts.chunk_id WHERE chunk_fts MATCH ?
                ORDER BY retrieval_rank,c.id LIMIT ? OFFSET ?''',(expression,limit,offset)).fetchall() if terms else []
            passages=[dict(r) for r in rows]
            for row in passages:
                if hashlib.sha256(row['text'].encode()).hexdigest()!=row['sha256']:raise ValueError('PASSAGE_HASH_MISMATCH')
        return {'query_literal':query,'match_policy':match,'total_matching_passages':total,'offset':offset,
            'next_offset':offset+len(passages) if offset+len(passages)<total else None,
            'passages':passages,'state':'DOCUMENTARY_PASSAGES_RECOVERED' if total else 'INVESTIGATION_OPEN_QUERY_PRESERVED',
            'coverage_is_complete':False,'retrieval_rank_is_truth':False,'production_authority':False,
            'publication_permission':False,'knowledge_access_does_not_transfer_architectural_ownership':True}

    def context(self,chunk_id,*,neighbours=1):
        if type(neighbours) is not int or not 0<=neighbours<=5:raise ValueError('INVALID_CONTEXT_RADIUS')
        with closing(self._connect()) as con:
            row=con.execute('SELECT * FROM chunks WHERE id=?',(chunk_id,)).fetchone()
            if row is None:raise KeyError('UNKNOWN_PASSAGE')
            return [dict(x) for x in con.execute('SELECT * FROM chunks WHERE source_id=? AND ordinal BETWEEN ? AND ? ORDER BY ordinal',
                (row['source_id'],row['ordinal']-neighbours,row['ordinal']+neighbours))]

    def relations(self,chunk_id):
        with closing(self._connect()) as con:
            return [dict(x) for x in con.execute('''SELECT r.*,n.type AS object_type,n.literal AS object_literal FROM relations r
            JOIN nodes n ON n.id=r.object WHERE r.subject=? ORDER BY r.id''',('chunk:'+chunk_id,))]

    def document(self,source_id):
        with closing(self._connect()) as con:
            row=con.execute('SELECT * FROM documents WHERE id=?',(source_id,)).fetchone()
            if row is None:raise KeyError('UNKNOWN_SOURCE')
            record=dict(row)
            if hashlib.sha256(record['literal_text'].encode()).hexdigest()!=record['sha256']:raise ValueError('SOURCE_HASH_MISMATCH')
            record['metadata']=json.loads(record.pop('metadata_json'))
            return record
