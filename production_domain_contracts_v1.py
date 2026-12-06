from __future__ import annotations

import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any


KNOWLEDGE_QUERIES = {
    "animation": "animacao OR animação",
    "animated_drawing": "desenho AND animado",
    "cinema_film": "cinema OR filme",
    "audiovisual_production": "audiovisual OR (producao AND audiovisual) OR (produção AND audiovisual)",
    "three_d": "blender OR webgl OR 3d",
    "atlas_vivo": "atlas AND vivo",
    "ptservidor": "ptservidor",
}


def production_domains(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    milk_domain = os.environ.get("MILK_PUBLIC_DOMAIN", "").strip()
    atlas_domain = os.environ.get("ATLAS_PUBLIC_DOMAIN", "").strip()
    collision = bool(milk_domain and atlas_domain and milk_domain.casefold() == atlas_domain.casefold())
    return {
        "schema": "milk.production_domains.v1",
        "separation_valid": not collision,
        "domain_collision": collision,
        "milk_institutional": {
            "owner": "MILK",
            "public_domain": milk_domain or "UNCONFIGURED",
            "capabilities": ["animation_3d", "film", "animated_drawing", "audiovisual_production"],
            "asset_namespace": "MILK_PRODUCTION",
            "atlas_assets_accepted": False,
        },
        "atlas_vivo": {
            "owner": "ATLAS_VIVO_MILK",
            "public_domain": atlas_domain or "UNCONFIGURED",
            "capabilities": ["territorial_visualization", "webgl2", "cartography", "fala", "geospatial_3d"],
            "asset_namespace": "ATLAS_PRODUCTION",
            "institutional_media_assets_accepted": False,
            "local_source": str(root / "atlas_infra"),
        },
        "shared_knowledge_policy": "REFERENCE_WITH_PROVENANCE_ONLY",
        "shared_credentials": False,
        "shared_publish_target": False,
        "publication_executed": False,
        "deploy_executed": False,
    }


def knowledge_coverage(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    library = (
        root.parent
        / "AppData/Local/MILK_BIBLIOTECA_COGNITIVA_SOBERANA_PERMANENTE"
        / "MILK_BIBLIOTECA_PERMANENTE.sqlite"
    )
    connection = sqlite3.connect(f"file:{library.as_posix()}?mode=ro&immutable=1", uri=True)
    try:
        counts = {
            name: int(connection.execute(
                "SELECT count(*) FROM chunks_fts WHERE chunks_fts MATCH ?", (query,)
            ).fetchone()[0])
            for name, query in KNOWLEDGE_QUERIES.items()
        }
    finally:
        connection.close()
    return {
        "schema": "milk.production_knowledge_coverage.v1",
        "counts": counts,
        "all_topics_present": all(value > 0 for value in counts.values()),
        "library_read_only": True,
        "reindexed": False,
        "training_executed": False,
        "limitation": "Occurrence coverage proves retrievability, not mastery or production quality.",
    }


def toolchain_status(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    tools = {name: shutil.which(name) for name in ("node", "npm", "docker", "blender", "ffmpeg")}
    atlas = root / "atlas_infra"
    return {
        "tools": tools,
        "atlas_source_present": atlas.is_dir(),
        "atlas_frontend_present": (atlas / "frontend/index.html").is_file(),
        "atlas_backend_present": (atlas / "backend/src/server.js").is_file(),
        "atlas_dependencies_installed": (atlas / "backend/node_modules").is_dir(),
        "media_render_toolchain_complete": bool(tools["blender"] and tools["ffmpeg"]),
        "atlas_build_toolchain_present": bool(tools["node"] and tools["npm"] and tools["docker"]),
    }
