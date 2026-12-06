from __future__ import annotations
from pathlib import Path
import json

def render_markdown(snapshot: dict) -> str:
    lines=["# MILK MAIS Nervous System V2",""]
    lines.append("## Purpose")
    lines.append("Distributed architectural immune observation without production authority.")
    lines.append("")
    for section,value in snapshot.items():
        lines.append(f"## {section}")
        lines.append("```json")
        lines.append(json.dumps(value,ensure_ascii=False,indent=2))
        lines.append("```")
        lines.append("")
    return "\n".join(lines)
