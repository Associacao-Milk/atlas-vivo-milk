from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple
import csv
import gzip
import hashlib
import html
import importlib.util
import io
import json
import os
import re
import sqlite3
import sys
import zipfile
import xml.etree.ElementTree as ET

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

TEXT_EXTS = {".txt", ".md", ".csv", ".tsv", ".json", ".jsonl", ".html", ".htm"}
STRUCTURED_EXTS = {".xlsx", ".docx"}
SUPPORTED_EXTS = TEXT_EXTS | STRUCTURED_EXTS

SENSITIVE_NAME_PATTERNS = (
    "accounts.google",
    "password",
    "senha",
    "credential",
    "credencial",
    "secret",
    "token",
    "private_key",
    "id_rsa",
)

NONPUBLIC_NAME_PATTERNS = (
    "nao_publicar",
    "não_publicar",
    "teste_",
    "snapshot",
    "backup",
    "revisao",
    "revisão",
)

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def stable_hash(value: Any) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    title: str
    path: str
    sha256: str
    bytes: int
    source_type: str
    authority_state: str
    visibility: str
    publishable: bool
    valid_time: Optional[str] = None
    recorded_time: Optional[str] = None

@dataclass(frozen=True)
class ChunkRecord:
    chunk_id: str
    source_id: str
    location: str
    original_text: str
    original_sha256: str
    authority_state: str
    visibility: str
    publishable: bool
    interpretation_status: str = "SOURCE_ONLY"

@dataclass(frozen=True)
class RelationRecord:
    edge_id: str
    src: str
    dst: str
    relation: str
    weight: float
    speculative: bool
    human_validation_required: bool

class SourceAuthorityPolicy:
    """
    Conservative by construction:
    - every new source begins restricted and non-publishable;
    - filenames may lower authority, never raise it to canonical truth;
    - promotion requires external human validation.
    """

    def classify(self, title: str) -> Mapping[str, Any]:
        low = title.lower()
        if any(x in low for x in SENSITIVE_NAME_PATTERNS):
            return {
                "authority_state": "CONFIDENTIAL_SENSITIVE",
                "visibility": "confidential",
                "publishable": False,
                "ingest_content": False,
                "reason": "SENSITIVE_NAME_PATTERN",
            }
        if any(x in low for x in NONPUBLIC_NAME_PATTERNS):
            return {
                "authority_state": "TEST_SNAPSHOT_OR_NONPUBLIC",
                "visibility": "restricted",
                "publishable": False,
                "ingest_content": True,
                "reason": "NONPUBLIC_NAME_PATTERN",
            }
        return {
            "authority_state": "UNRESOLVED_SOURCE",
            "visibility": "restricted",
            "publishable": False,
            "ingest_content": True,
            "reason": "DEFAULT_CONSERVATIVE",
        }

class XlsxReadOnlyReader:
    def _shared_strings(self, z: zipfile.ZipFile) -> List[str]:
        try:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        except KeyError:
            return []
        out = []
        for si in root.findall(f"{{{NS_MAIN}}}si"):
            parts = []
            for t in si.iter(f"{{{NS_MAIN}}}t"):
                parts.append(t.text or "")
            out.append("".join(parts))
        return out

    def _cell(self, c: ET.Element, shared: Sequence[str]) -> Tuple[str, Optional[str]]:
        typ = c.attrib.get("t")
        f = c.find(f"{{{NS_MAIN}}}f")
        v = c.find(f"{{{NS_MAIN}}}v")

        if typ == "inlineStr":
            t = c.find(f".//{{{NS_MAIN}}}t")
            val = t.text if t is not None else ""
        elif v is None:
            val = ""
        elif typ == "s":
            try:
                val = shared[int(v.text)]
            except Exception:
                val = v.text or ""
        elif typ == "b":
            val = "TRUE" if v.text == "1" else "FALSE"
        else:
            val = v.text or ""

        return val, (f.text if f is not None else None)

    def sheet_names(self, path: Path) -> List[str]:
        with zipfile.ZipFile(path) as z:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            return [s.attrib["name"] for s in wb.find(f"{{{NS_MAIN}}}sheets")]

    def rows(self, path: Path) -> Iterator[Tuple[str, str, str]]:
        """
        yields (sheet_name, row_ref, exact-derived-row-text)
        Source file is opened read-only by zipfile.
        """
        with zipfile.ZipFile(path) as z:
            shared = self._shared_strings(z)
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            relmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}

            for s in wb.find(f"{{{NS_MAIN}}}sheets"):
                name = s.attrib["name"]
                rid = s.attrib[f"{{{NS_REL}}}id"]
                target = relmap[rid]
                xml_path = "xl/" + target if not target.startswith("xl/") else target

                try:
                    root = ET.fromstring(z.read(xml_path))
                except KeyError:
                    continue

                for row in root.findall(f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"):
                    cells = []
                    for c in row.findall(f"{{{NS_MAIN}}}c"):
                        ref = c.attrib.get("r", "")
                        val, formula = self._cell(c, shared)
                        if val == "" and not formula:
                            continue
                        cells.append(
                            f"{ref}={val}"
                            + (f" [FORMULA={formula}]" if formula else "")
                        )
                    if cells:
                        yield name, row.attrib.get("r", ""), " | ".join(cells)

class DocxReadOnlyReader:
    def paragraphs(self, path: Path) -> Iterator[Tuple[str, str]]:
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
            w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            idx = 0
            for p in root.iter(w + "p"):
                text = "".join((t.text or "") for t in p.iter(w + "t")).strip()
                if text:
                    idx += 1
                    yield str(idx), text

class TextReadOnlyReader:
    def paragraphs(self, path: Path) -> Iterator[Tuple[str, str]]:
        text = path.read_text(encoding="utf-8", errors="replace")
        blocks = re.split(r"\n\s*\n", text)
        idx = 0
        for block in blocks:
            block = block.strip()
            if block:
                idx += 1
                yield str(idx), block

class KnowledgeShadow:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db = sqlite3.connect(self.db_path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS sources(
            source_id TEXT PRIMARY KEY,
            title TEXT,
            path TEXT,
            sha256 TEXT,
            bytes INTEGER,
            source_type TEXT,
            authority_state TEXT,
            visibility TEXT,
            publishable INTEGER,
            valid_time TEXT,
            recorded_time TEXT
        );
        CREATE TABLE IF NOT EXISTS chunks(
            chunk_id TEXT PRIMARY KEY,
            source_id TEXT,
            location TEXT,
            original_text TEXT,
            original_sha256 TEXT,
            authority_state TEXT,
            visibility TEXT,
            publishable INTEGER,
            interpretation_status TEXT
        );
        CREATE TABLE IF NOT EXISTS nodes(
            node_id TEXT PRIMARY KEY,
            kind TEXT,
            label TEXT,
            source_id TEXT,
            payload_json TEXT
        );
        CREATE TABLE IF NOT EXISTS edges(
            edge_id TEXT PRIMARY KEY,
            src TEXT,
            dst TEXT,
            relation TEXT,
            weight REAL,
            speculative INTEGER,
            human_validation_required INTEGER,
            payload_json TEXT
        );
        CREATE TABLE IF NOT EXISTS contexts(
            context_id TEXT PRIMARY KEY,
            source_id TEXT,
            location TEXT,
            payload_json TEXT
        );
        CREATE TABLE IF NOT EXISTS versions(
            version_id TEXT PRIMARY KEY,
            source_id TEXT,
            valid_time TEXT,
            recorded_time TEXT,
            source_sha256 TEXT
        );
        CREATE TABLE IF NOT EXISTS contradictions(
            contradiction_id TEXT PRIMARY KEY,
            source_a TEXT,
            source_b TEXT,
            key_text TEXT,
            value_a TEXT,
            value_b TEXT,
            status TEXT
        );
        """)

    def close(self):
        self.db.commit()
        self.db.close()

    def insert_source(self, s: SourceRecord):
        self.db.execute(
            "INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                s.source_id, s.title, s.path, s.sha256, s.bytes, s.source_type,
                s.authority_state, s.visibility, int(s.publishable),
                s.valid_time, s.recorded_time,
            ),
        )
        self.db.execute(
            "INSERT OR REPLACE INTO versions VALUES(?,?,?,?,?)",
            (
                "version:" + stable_hash([s.source_id, s.sha256, s.valid_time])[:24],
                s.source_id, s.valid_time, s.recorded_time, s.sha256
            )
        )

    def insert_chunk(self, c: ChunkRecord):
        self.db.execute(
            "INSERT OR REPLACE INTO chunks VALUES(?,?,?,?,?,?,?,?,?)",
            (
                c.chunk_id, c.source_id, c.location, c.original_text,
                c.original_sha256, c.authority_state, c.visibility,
                int(c.publishable), c.interpretation_status,
            ),
        )
        node_id = "node:" + c.chunk_id.split(":")[-1]
        self.db.execute(
            "INSERT OR REPLACE INTO nodes VALUES(?,?,?,?,?)",
            (
                node_id, "SOURCE_EVIDENCE", c.location, c.source_id,
                json.dumps({"chunk_id": c.chunk_id}, ensure_ascii=False),
            ),
        )
        self.db.execute(
            "INSERT OR REPLACE INTO contexts VALUES(?,?,?,?)",
            (
                "context:" + c.chunk_id.split(":")[-1], c.source_id, c.location,
                json.dumps({
                    "authority_state": c.authority_state,
                    "visibility": c.visibility,
                    "publishable": False,
                    "seer_humanx_inner_truth_claim": False,
                    "dialogia": "PRESERVE_OPEN_MEANING",
                    "interpretation_status": c.interpretation_status,
                }, ensure_ascii=False),
            ),
        )

    def link(self, r: RelationRecord):
        self.db.execute(
            "INSERT OR REPLACE INTO edges VALUES(?,?,?,?,?,?,?,?)",
            (
                r.edge_id, r.src, r.dst, r.relation, r.weight,
                int(r.speculative), int(r.human_validation_required),
                json.dumps(asdict(r), ensure_ascii=False),
            ),
        )

    def counts(self) -> Mapping[str, int]:
        out = {}
        for t in ("sources","chunks","nodes","edges","contexts","versions","contradictions"):
            out[t] = self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        return out

class ReadOnlyAbsorber:
    def __init__(self, shadow: KnowledgeShadow):
        self.shadow = shadow
        self.policy = SourceAuthorityPolicy()

    def absorb_file(
        self,
        path: Path,
        *,
        source_id: Optional[str] = None,
        valid_time: Optional[str] = None,
        max_chunks: Optional[int] = None,
    ) -> Mapping[str, Any]:
        path = Path(path).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)

        ext = path.suffix.lower()
        if ext not in SUPPORTED_EXTS:
            return {
                "status": "UNSUPPORTED_PRESERVED_AS_SOURCE_ONLY",
                "path": str(path),
                "extension": ext,
                "sha256": sha256_file(path),
            }

        before = sha256_file(path)
        rule = self.policy.classify(path.name)

        s = SourceRecord(
            source_id=source_id or ("source:" + before[:24]),
            title=path.name,
            path=str(path),
            sha256=before,
            bytes=path.stat().st_size,
            source_type=ext.lstrip("."),
            authority_state=rule["authority_state"],
            visibility=rule["visibility"],
            publishable=False,
            valid_time=valid_time,
            recorded_time=None,
        )
        self.shadow.insert_source(s)

        if not rule["ingest_content"]:
            after = sha256_file(path)
            if before != after:
                raise RuntimeError("SOURCE_MUTATED")
            return {
                "status": "SOURCE_REGISTERED_CONTENT_BLOCKED",
                "source_id": s.source_id,
                "sha256_unchanged": True,
                "chunks": 0,
            }

        emitted = 0

        def emit(location: str, text: str):
            nonlocal emitted
            if max_chunks is not None and emitted >= max_chunks:
                return False
            cid = "chunk:" + stable_hash([before, location, text])[:28]
            self.shadow.insert_chunk(
                ChunkRecord(
                    chunk_id=cid,
                    source_id=s.source_id,
                    location=location,
                    original_text=text,
                    original_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    authority_state=s.authority_state,
                    visibility=s.visibility,
                    publishable=False,
                )
            )
            emitted += 1
            return True

        if ext == ".xlsx":
            reader = XlsxReadOnlyReader()
            for sheet, row, text in reader.rows(path):
                if not emit(f"{sheet}!{row}", text):
                    break
        elif ext == ".docx":
            reader = DocxReadOnlyReader()
            for para, text in reader.paragraphs(path):
                if not emit("paragraph:" + para, text):
                    break
        else:
            reader = TextReadOnlyReader()
            for para, text in reader.paragraphs(path):
                if not emit("block:" + para, text):
                    break

        self.shadow.db.commit()
        after = sha256_file(path)
        if before != after:
            raise RuntimeError("SOURCE_MUTATED")

        return {
            "status": "ABSORBED_TO_SHADOW",
            "source_id": s.source_id,
            "sha256_before": before,
            "sha256_after": after,
            "sha256_unchanged": True,
            "chunks": emitted,
            "visibility": s.visibility,
            "publishable": False,
            "training_executed": False,
        }

class LocalSyncDiscovery:
    """
    No recursive discovery. Only explicit path or top-level known Nextcloud names.
    """

    @staticmethod
    def nextcloud_candidates(home: Path) -> List[Path]:
        home = Path(home)
        out = []
        explicit = os.environ.get("MILK_NEXTCLOUD_ROOT")
        if explicit:
            p = Path(explicit)
            if p.is_dir():
                out.append(p.resolve())

        direct = home / "Nextcloud"
        if direct.is_dir():
            out.append(direct.resolve())

        if home.is_dir():
            for child in home.iterdir():
                if child.is_dir() and child.name.lower().startswith("nextcloud"):
                    out.append(child.resolve())

        dedup = []
        seen = set()
        for p in out:
            s = str(p)
            if s not in seen:
                dedup.append(p); seen.add(s)
        return dedup

    @staticmethod
    def inventory(
        root: Path,
        *,
        max_files: int = 200,
    ) -> Mapping[str, Any]:
        root = Path(root).resolve()
        if not root.is_dir():
            raise NotADirectoryError(root)

        files = []
        for base, dirs, names in os.walk(root):
            # avoid hidden/system/cache trees
            dirs[:] = [
                d for d in dirs
                if not d.startswith(".")
                and d.lower() not in {"cache","tmp","temp","__pycache__"}
            ]
            for name in names:
                p = Path(base) / name
                ext = p.suffix.lower()
                if ext not in SUPPORTED_EXTS and ext not in {".pdf",".png",".jpg",".jpeg",".webp",".zip"}:
                    continue
                rule = SourceAuthorityPolicy().classify(name)
                files.append({
                    "path": str(p),
                    "relative_path": str(p.relative_to(root)),
                    "bytes": p.stat().st_size,
                    "extension": ext,
                    "authority_state": rule["authority_state"],
                    "visibility": rule["visibility"],
                    "publishable": False,
                })
                if len(files) >= max_files:
                    return {
                        "root": str(root),
                        "files": files,
                        "limit_reached": True,
                        "write_executed": False,
                    }
        return {
            "root": str(root),
            "files": files,
            "limit_reached": False,
            "write_executed": False,
        }

class Wave44Bridge:
    def __init__(self, runtime_path: Path):
        runtime_path = Path(runtime_path).resolve()
        name = "milk_wave44_for_wave45"
        spec = importlib.util.spec_from_file_location(name, runtime_path)
        if spec is None or spec.loader is None:
            raise ImportError("CANNOT_LOAD_WAVE44")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        self.module = module

    def validate_dialogic_contract(self) -> bool:
        o = self.module.SEERHUMANXDialogiaOrchestrator()
        u = self.module.UncertaintyVector(interpretation=0.5)
        r = o.prepare_dialogic_action(
            person_ref="SOURCE_ONLY",
            exact_words="source-derived chunk",
            uncertainty=u,
            consequence=0.2,
            reversibility=1.0,
            interruption_cost=0.0,
            has_contradiction=False,
            silence_present=False,
        )
        return (
            r["concept"] == "SEER HUMANX"
            and r["truth_claim_about_inner_life"] is False
            and r["persistent_personal_state_unchanged"] is True
        )
