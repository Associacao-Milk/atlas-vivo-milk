"""Integrate the disk cache through the existing legacy retriever interface."""

from collections.abc import Sequence
from contextlib import closing
from pathlib import Path
import json
import zlib

from .legacy_disk_index import _open_readonly, open_cache


class CachedChunks(Sequence):
    """Keep metadata available without materializing the corpus in memory."""

    def __init__(self, path: Path, count: int):
        self.path = path
        self.count = count

    def __len__(self):
        return self.count

    def __getitem__(self, key):
        if isinstance(key, slice):
            return [self[i] for i in range(*key.indices(self.count))]
        if key < 0:
            key += self.count
        if not 0 <= key < self.count:
            raise IndexError(key)
        with closing(_open_readonly(self.path)) as db:
            row = db.execute("SELECT payload FROM chunks WHERE idx=?", (key,)).fetchone()
        if row is None:
            raise IndexError(key)
        return json.loads(zlib.decompress(row[0]))

    def __iter__(self):
        with closing(_open_readonly(self.path)) as db:
            for (payload,) in db.execute("SELECT payload FROM chunks ORDER BY idx"):
                yield json.loads(zlib.decompress(payload))


def open_federated_cache(state: Path, documents: Path):
    retriever = open_cache(state / "retriever_cache" / "LEGACY_DISK_CACHE.json", documents)
    if retriever is not None:
        retriever.chunks = CachedChunks(retriever.path, retriever.chunk_count)
    return retriever
