from __future__ import annotations
from pathlib import Path
import ast, hashlib, json

def sha256(p: Path) -> str:
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def observe_source_tree(src: Path) -> dict:
    modules=[]
    parse_failures=[]
    bridge_signals=0
    for p in sorted(src.glob("*.py")):
        txt=p.read_text(encoding="utf-8",errors="replace")
        bridge_signals += txt.count("install_runtime_bridge")
        ok=True
        err=None
        try:
            ast.parse(txt)
        except Exception as exc:
            ok=False
            err=f"{type(exc).__name__}: {exc}"
            parse_failures.append({"module":p.name,"error":err})
        modules.append({"module":p.name,"sha256":sha256(p),"bytes":p.stat().st_size,"ast_parse_ok":ok})
    return {
        "module_count":len(modules),
        "modules":modules,
        "parse_failure_count":len(parse_failures),
        "parse_failures":parse_failures,
        "runtime_bridge_signal_count":bridge_signals,
    }
