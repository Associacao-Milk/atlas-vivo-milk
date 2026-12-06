from __future__ import annotations
import json
from pathlib import Path

def save(path, attachments):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({"attachments":attachments},ensure_ascii=False,indent=2),encoding="utf-8")
    return str(p)
