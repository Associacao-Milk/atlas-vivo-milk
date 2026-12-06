from __future__ import annotations

import hashlib
import heapq
import math
import os
import pickle
import re
import sqlite3
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Callable

from .models import RetrievalHit


EmbeddingFunction = Callable[[list[str]], list[list[float]]]
TOKEN = re.compile(r"[a-z0-9]+", flags=re.IGNORECASE)


@lru_cache(maxsize=1)
def _combining_deletions() -> dict[int, None]:
    return dict.fromkeys(code for code in range(0x110000) if unicodedata.combining(chr(code)))


def _features(text: str) -> list[str]:
    if text.isascii():
        normalised = text.lower()
    else:
        normalised = unicodedata.normalize("NFKD", text.casefold()).translate(_combining_deletions())
    tokens = TOKEN.findall(normalised)
    return tokens + [f"{left} {right}" for left, right in zip(tokens, tokens[1:])]


def _normalise_sparse(vector: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(value * value for value in vector.values()))
    return {key: value / norm for key, value in vector.items()} if norm else {}


def _cosine(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return sum(a * b for a, b in zip(left, right)) / (left_norm * right_norm)


def _normalise_scores(scores: list[float]) -> list[float]:
    if not scores:
        return []
    low, high = min(scores), max(scores)
    if math.isclose(low, high):
        return [1.0 if high > 0 else 0.0 for _ in scores]
    return [(score - low) / (high - low) for score in scores]


# MILK_RETRIEVAL_CONTENT_SIGNATURE_V2
def _signature(
    chunks: list[dict],
    max_features: int,
    semantic_enabled: bool,
) -> str:
    """
    Cache identificado pelo conteúdo pesquisável real,
    configuração lexical e modalidade semântica.
    """
    digest = hashlib.sha1()

    digest.update(
        (
            "milk-retrieval-v2"
            f"|chunks={len(chunks)}"
            f"|max_features={max_features}"
            f"|semantic={int(semantic_enabled)}"
        ).encode("utf-8")
    )

    for item in chunks:

        chunk_id = str(
            item.get("chunk_id")
            or item.get("id")
            or ""
        )

        text = str(
            item.get("text", "")
        )

        digest.update(
            chunk_id.encode(
                "utf-8",
                "ignore",
            )
        )

        digest.update(
            hashlib.sha1(
                text.encode(
                    "utf-8",
                    "ignore",
                )
            ).digest()
        )

    return digest.hexdigest()


class HybridRetriever:
    """Pesquisa TF-IDF esparsa e embeddings, com cache em disco."""

    def __init__(
        self,
        chunks: list[dict],
        embed: EmbeddingFunction | None = None,
        max_features: int = 50_000,
        cache_dir: str | None = None,
    ):
        self.chunks = chunks
        self.embed = embed
        self.idf: dict[str, float] = {}
        self.lexical_vectors: list[dict[str, float]] = []
        self.semantic_matrix: list[list[float]] | None = None
        if not chunks:
            return

        signature = _signature(chunks, max_features, embed is not None)
        cache_path = None
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)
            cache_path = os.path.join(cache_dir, f"retriever_{signature}.pkl")
            if os.path.exists(cache_path):
                try:
                    with open(cache_path, "rb") as handle:
                        cached = pickle.load(handle)
                    self.idf = cached["idf"]
                    self.lexical_vectors = cached["lexical_vectors"]
                    self.semantic_matrix = cached.get("semantic_matrix")
                    print(f"[retriever] cache carregada: {len(self.chunks)} chunks", file=sys.stderr)
                    return
                except Exception as error:
                    print(f"[retriever] cache invalida ({error}); a reconstruir", file=sys.stderr)

        started = time.time()
        term_counts = [Counter(_features(item["text"])) for item in chunks]
        document_frequency: Counter[str] = Counter()
        for counts in term_counts:
            document_frequency.update(counts.keys())
        selected = {
            term for term, _frequency in document_frequency.most_common(max_features)
        }
        total = len(chunks)
        self.idf = {
            term: math.log((1 + total) / (1 + document_frequency[term])) + 1.0
            for term in selected
        }
        total_chunks = len(chunks)
        for index, counts in enumerate(term_counts):
            self.lexical_vectors.append(self._vectorise_counts(counts))
            counts.clear()
            if (index + 1) % 5000 == 0:
                elapsed = time.time() - started
                print(f"[retriever] indice lexical: {index + 1}/{total_chunks} chunks ({elapsed:.0f}s)", file=sys.stderr)
        if embed:
            print(f"[retriever] a calcular embeddings para {total_chunks} chunks...", file=sys.stderr)
            vectors = embed([item["text"] for item in chunks])
            if len(vectors) != len(chunks):
                raise ValueError("o servico de embeddings devolveu uma contagem invalida")
            self.semantic_matrix = [[float(value) for value in vector] for vector in vectors]
        if cache_path:
            temporary_cache = None
            try:
                with tempfile.NamedTemporaryFile(mode="wb", dir=cache_dir, delete=False, suffix=".tmp") as handle:
                    temporary_cache = Path(handle.name)
                    pickle.dump(
                        {
                            "idf": self.idf,
                            "lexical_vectors": self.lexical_vectors,
                            "semantic_matrix": self.semantic_matrix,
                        },
                        handle,
                        protocol=pickle.HIGHEST_PROTOCOL,
                    )
                os.replace(temporary_cache, cache_path)
                print(f"[retriever] cache guardada ({time.time() - started:.0f}s)", file=sys.stderr)
            except Exception as error:
                print(f"[retriever] nao foi possivel guardar a cache: {error}", file=sys.stderr)
            finally:
                if temporary_cache is not None:
                    temporary_cache.unlink(missing_ok=True)

    def _vectorise_counts(self, counts: Counter[str]) -> dict[str, float]:
        weighted = {
            term: (1.0 + math.log(count)) * self.idf[term]
            for term, count in counts.items()
            if term in self.idf and count > 0
        }
        return _normalise_sparse(weighted)

    def _lexical_scores(self, query: str) -> list[float]:
        query_vector = self._vectorise_counts(Counter(_features(query)))
        return [
            sum(weight * document.get(term, 0.0) for term, weight in query_vector.items())
            for document in self.lexical_vectors
        ]


    def search(self, query: str, limit: int = 5, visibility: set[str] | None = None) -> list[RetrievalHit]:
        if not self.chunks or not query.strip() or not self.idf or limit <= 0:
            return []
        lexical = self._lexical_scores(query)
        semantic: list[float] | None = None
        if self.embed and self.semantic_matrix is not None:
            query_vectors = self.embed([query])
            if len(query_vectors) != 1:
                raise ValueError("o servico de embeddings nao devolveu a pergunta")
            semantic = [_cosine(query_vectors[0], vector) for vector in self.semantic_matrix]
        lexical_n = _normalise_scores(lexical)
        semantic_n = _normalise_scores(semantic) if semantic is not None else None
        combined = lexical_n if semantic_n is None else [
            0.45 * lexical_score + 0.55 * semantic_score
            for lexical_score, semantic_score in zip(lexical_n, semantic_n)
        ]
        allowed = [
            not visibility or item.get("metadata", {}).get("visibility") in visibility
            for item in self.chunks
        ]
        # MILK_EXACT_PHRASE_RANK_V1
        # Mantem TF-IDF / semantica intactos.
        # Uma ocorrencia literal completa da pergunta tem prioridade de ranking,
        # evitando que fragmentos irrelevantes normalizados recebam precedencia.
        query_phrase = query.strip().casefold()
        exact_phrase = [
            bool(
                query_phrase
                and query_phrase in item.get("text", "").casefold()
            )
            for item in self.chunks
        ]

        order = heapq.nlargest(
            limit,
            range(len(self.chunks)),
            key=lambda position: (
                1 if exact_phrase[position] and allowed[position] else 0,
                combined[position] * (
                    1.0 if allowed[position] else 0.0
                ),
            ),
        )
        return [
            RetrievalHit(
                chunk_id=self.chunks[position].get('chunk_id', ''),
                source_id=self.chunks[position].get('source_id', ''),
                score=combined[position],
                lexical_score=lexical_n[position],
                semantic_score=semantic_n[position] if semantic_n is not None else None,
                text=self.chunks[position].get('text', ''),
                metadata={
                    **dict(self.chunks[position].get('metadata', {})),
                    "retrieval_exact_phrase": bool(
                        exact_phrase[position]
                    ),
                    "retrieval_rare_term_fallback": bool(
                        exact_phrase[position]
                        and combined[position] <= 0.0
                    ),
                },
            )
            for position in order
            if allowed[position] and (combined[position] > 0.0 or exact_phrase[position]) # MILK_RARE_EXACT_RECALL_V1
        ]


class CanonicalLibraryRetriever:
    """Read-only FTS access to the complete canonical V4B library.

    This adapter uses the already-built SQLite FTS index. It never creates,
    updates, reindexes, trains, or promotes content.
    """

    def __init__(self, database: str | Path):
        self.database = Path(database).resolve()
        if not self.database.is_file():
            raise FileNotFoundError(self.database)
        with self._connect() as connection:
            quick_check = connection.execute("PRAGMA quick_check").fetchone()[0]
            if quick_check != "ok":
                raise RuntimeError(f"CANONICAL_LIBRARY_CHECK_FAILED:{quick_check}")
            self.chunk_count = int(
                connection.execute("SELECT count(*) FROM chunks").fetchone()[0]
            )

    def _connect(self) -> sqlite3.Connection:
        uri = f"file:{self.database.as_posix()}?mode=ro&immutable=1"
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _query(text: str, operator: str) -> str:
        tokens = []
        for token in _features(text):
            if " " not in token and token not in tokens:
                tokens.append(token)
        return f" {operator} ".join(f'"{token}"' for token in tokens[:16])

    def search(
        self,
        query: str,
        limit: int = 5,
        visibility: set[str] | None = None,
    ) -> list[RetrievalHit]:
        if not query.strip() or limit <= 0:
            return []
        # V4B has conservative governance metadata. It is available only to
        # local/restricted retrieval unless a separate human validation exists.
        if visibility and "restrita" not in visibility:
            return []
        sql = """
            SELECT c.chunk_id, c.doc_id, c.ordinal, c.locator, c.text,
                   c.text_sha, d.source_ref, d.rights, bm25(chunks_fts) AS rank
            FROM chunks_fts
            JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id
            LEFT JOIN docs d ON d.doc_id = c.doc_id
            WHERE chunks_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """
        rows = []
        with self._connect() as connection:
            and_query = self._query(query, "AND")
            if and_query:
                rows = connection.execute(sql, (and_query, limit)).fetchall()
            if not rows:
                or_query = self._query(query, "OR")
                if or_query:
                    rows = connection.execute(sql, (or_query, limit)).fetchall()
        return [
            RetrievalHit(
                chunk_id=str(row["chunk_id"]),
                source_id=str(row["doc_id"]),
                score=1.0 / (position + 1),
                lexical_score=1.0 / (position + 1),
                semantic_score=None,
                text=str(row["text"]),
                metadata={
                    "visibility": "restrita",
                    "rgpd_status": "por_validar",
                    "publication_permission": False,
                    "external_transmission_permission": False,
                    "source_authority": "ATTRIBUTED_CANONICAL_LIBRARY_V4B",
                    "source_ref": row["source_ref"],
                    "rights": row["rights"],
                    "locator": row["locator"],
                    "ordinal": row["ordinal"],
                    "sha256": row["text_sha"],
                    "read_only": True,
                },
            )
            for position, row in enumerate(rows)
        ]


class FederatedCanonicalRetriever:
    """Unifies V4B coverage with the legacy retriever without mutation."""

    def __init__(
        self,
        canonical: CanonicalLibraryRetriever,
        legacy: HybridRetriever | None = None,
    ):
        self.canonical = canonical
        self.legacy = legacy
        self.canonical_chunks = canonical.chunk_count
        self.legacy_chunks = len(legacy.chunks) if legacy is not None else 0
        self.mode = "CANONICAL_V4B_PLUS_LEGACY_READ_ONLY"

    def search(
        self,
        query: str,
        limit: int = 5,
        visibility: set[str] | None = None,
    ) -> list[RetrievalHit]:
        breadth = max(limit * 3, limit)
        sources = [self.canonical.search(query, breadth, visibility)]
        if self.legacy is not None:
            sources.append(self.legacy.search(query, breadth, visibility))
        merged: dict[str, tuple[RetrievalHit, float]] = {}
        for results in sources:
            for rank, hit in enumerate(results, start=1):
                contribution = 1.0 / (60 + rank)
                previous = merged.get(hit.chunk_id)
                if previous is None:
                    merged[hit.chunk_id] = (hit, contribution)
                else:
                    merged[hit.chunk_id] = (previous[0], previous[1] + contribution)
        ordered = sorted(merged.values(), key=lambda item: item[1], reverse=True)
        return [
            replace(
                hit,
                score=score,
                metadata={
                    **hit.metadata,
                    "federated_retrieval": True,
                    "canonical_v4b_chunks": self.canonical_chunks,
                    "legacy_chunks": self.legacy_chunks,
                },
            )
            for hit, score in ordered[:limit]
        ]
