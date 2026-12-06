from __future__ import annotations
from pathlib import Path
import json

def count_files(path: Path, suffixes: tuple[str,...]=()) -> dict:
    if not path.exists():
        return {"exists":False,"files":0,"bytes":0}
    files=[]
    for p in path.rglob("*"):
        if not p.is_file(): continue
        if suffixes and p.suffix.lower() not in suffixes: continue
        files.append(p)
    return {"exists":True,"files":len(files),"bytes":sum(p.stat().st_size for p in files)}

def observe(root: Path) -> dict:
    data=root/"data"
    models=root/"models"
    learning=root/"_MILK_LEARNING"
    baselines=root/"_MILK_BASELINES"
    return {
        "data":count_files(data),
        "models":count_files(models),
        "learning":count_files(learning),
        "baselines":count_files(baselines),
        "json_knowledge":count_files(data,(".json",".jsonl")),
        "text_knowledge":count_files(data,(".md",".txt")),
    }
