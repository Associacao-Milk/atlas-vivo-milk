from __future__ import annotations
import sqlite3
import json
from pathlib import Path

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS observations("
    "id INTEGER PRIMARY KEY AUTOINCREMENT,"
    "source_id TEXT NOT NULL,"
    "domain TEXT NOT NULL,"
    "territorial_scope TEXT,"
    "observed_at TEXT,"
    "payload_sha256 TEXT NOT NULL,"
    "license_id TEXT,"
    "protocol TEXT,"
    "modality TEXT,"
    "epistemic_state TEXT,"
    "metadata_json TEXT NOT NULL"
    ");"
    "CREATE INDEX IF NOT EXISTS idx_obs_source ON observations(source_id);"
    "CREATE INDEX IF NOT EXISTS idx_obs_domain ON observations(domain);"
    "CREATE INDEX IF NOT EXISTS idx_obs_time ON observations(observed_at);"
    "CREATE INDEX IF NOT EXISTS idx_obs_scope ON observations(territorial_scope);"
)

class TerritorialShadowStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as cx:
            cx.executescript(SCHEMA)

    def append(self, row):
        with sqlite3.connect(self.path) as cx:
            cx.execute(
                "INSERT INTO observations "
                "(source_id,domain,territorial_scope,observed_at,payload_sha256,license_id,protocol,modality,epistemic_state,metadata_json) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    row["source_id"],
                    row["domain"],
                    row.get("territorial_scope"),
                    row.get("observed_at"),
                    row["payload_sha256"],
                    row.get("license_id"),
                    row.get("protocol"),
                    row.get("modality"),
                    row.get("epistemic_state"),
                    json.dumps(row, ensure_ascii=False, sort_keys=True),
                ),
            )
            return cx.execute("select last_insert_rowid()").fetchone()[0]

    def count(self):
        with sqlite3.connect(self.path) as cx:
            return cx.execute("select count(*) from observations").fetchone()[0]
