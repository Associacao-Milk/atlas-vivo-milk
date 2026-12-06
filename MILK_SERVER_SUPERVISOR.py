from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(os.environ.get("MILK_CANONICAL_ROOT", r"C:\Users\Utilizador\MILK_AI_STATE_CANONICO")).resolve()
RECEIPTS = Path(os.environ.get("MILK_RECEIPTS_DIR", str(ROOT / "_MILK_RECOVERY_RECEIPTS"))).resolve()
STOP = RECEIPTS / "STOP_ECOSYSTEM"
LEGACY_STOP = RECEIPTS / "STOP_SERVER"
STATE = RECEIPTS / "ECOSYSTEM_SUPERVISOR_STATE.json"
SERVICES = {
    "MILK": ("milk_canonical_app:app", 8000),
    "MAIS": ("mais_canonical_app:app", 8010),
    "CDP": ("cdp_canonical_app:app", 8020),
    "ATLAS": ("atlas_canonical_app:app", 8030),
}

EXTERNAL_PROVIDER_VARIABLES = (
    "OPENAI_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "HF_TOKEN",
    "HUGGINGFACE_TOKEN",
)


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def python_console() -> Path:
    candidate = Path(sys.executable).with_name("python.exe")
    return candidate if candidate.is_file() else Path(sys.executable)


def listening(port: int) -> bool:
    with socket.socket() as sock:
        sock.settimeout(0.4)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def stop_child(child: subprocess.Popen) -> None:
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=5)


def spawn_service(name: str, module: str, port: int, environment: dict[str, str]) -> subprocess.Popen:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stdout = (RECEIPTS / f"{name}_{stamp}.out.log").open("ab")
    stderr = (RECEIPTS / f"{name}_{stamp}.err.log").open("ab")
    command = [
        str(python_console()), "-m", "uvicorn", module,
        "--host", "127.0.0.1", "--port", str(port),
    ]
    options = {
        "cwd": ROOT,
        "env": environment,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout,
        "stderr": stderr,
    }
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    child = subprocess.Popen(command, **options)
    child._milk_logs = (stdout, stderr)  # type: ignore[attr-defined]
    return child


def find_ollama() -> Path | None:
    command = shutil.which("ollama")
    if command:
        return Path(command)
    candidates = (
        Path.home() / "AppData/Local/Programs/Ollama/ollama.exe",
        Path.home() / "AppData/Local/Ollama/ollama.exe",
    )
    return next((path for path in candidates if path.is_file()), None)


def spawn_ollama(environment: dict[str, str]) -> subprocess.Popen | None:
    executable = find_ollama()
    if executable is None or listening(11434):
        return None
    stdout = (RECEIPTS / "OLLAMA.out.log").open("ab")
    stderr = (RECEIPTS / "OLLAMA.err.log").open("ab")
    options = {
        "cwd": ROOT,
        "env": environment,
        "stdin": subprocess.DEVNULL,
        "stdout": stdout,
        "stderr": stderr,
    }
    if os.name == "nt":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        options["start_new_session"] = True
    child = subprocess.Popen([str(executable), "serve"], **options)
    child._milk_logs = (stdout, stderr)  # type: ignore[attr-defined]
    return child


def close_logs(child: subprocess.Popen) -> None:
    for stream in getattr(child, "_milk_logs", ()):
        try:
            stream.close()
        except Exception:
            pass


def run() -> int:
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    for variable in EXTERNAL_PROVIDER_VARIABLES:
        environment.pop(variable, None)
    for variable in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        environment.pop(variable, None)
    environment["NO_PROXY"] = "127.0.0.1,localhost,::1"
    environment["no_proxy"] = environment["NO_PROXY"]
    environment["MILK_SOVEREIGN_LOCAL_ONLY"] = "1"
    environment["MILK_MODEL_PROVIDER"] = "OLLAMA_LOCAL"
    environment["OLLAMA_HOST"] = "127.0.0.1:11434"
    environment["OLLAMA_NOHISTORY"] = "1"
    environment["MILK_CANONICAL_ROOT"] = str(ROOT)
    inherited_pythonpath = environment.get("PYTHONPATH", "")
    environment["PYTHONPATH"] = os.pathsep.join([
        *(str(ROOT / name) for name in (".milk_runtime", "src", "lib", "")),
        inherited_pythonpath,
    ])
    children: dict[str, subprocess.Popen] = {}
    restarts = {name: 0 for name in SERVICES}
    ollama = spawn_ollama(environment)
    try:
        while not STOP.exists() and not LEGACY_STOP.exists():
            for name, (module, port) in SERVICES.items():
                child = children.get(name)
                if child is None or child.poll() is not None:
                    if child is not None:
                        close_logs(child)
                        restarts[name] += 1
                        time.sleep(1)
                    children[name] = spawn_service(name, module, port, environment)
            if ollama is not None and ollama.poll() is not None:
                close_logs(ollama)
                # Ollama can hand service ownership to its resident Windows
                # process. Do not create a restart storm when the child exits.
                ollama = None
            write_json(STATE, {
                "status": "RUNNING",
                "supervisor_engine": "PYTHONW_MULTI_SERVICE",
                "sovereignty": {
                    "mode": "LOCAL_ONLY",
                    "external_provider_keys_removed": True,
                    "non_loopback_python_egress_blocked": True,
                    "model_provider": "OLLAMA_LOCAL",
                },
                "supervisor_pid": os.getpid(),
                "at": now(),
                "services": {
                    name: {
                        "pid": children[name].pid,
                        "port": port,
                        "url": f"http://127.0.0.1:{port}/",
                        "listening": listening(port),
                        "restart_count": restarts[name],
                    }
                    for name, (_, port) in SERVICES.items()
                },
                "ollama": {
                    "available": find_ollama() is not None,
                    "pid": ollama.pid if ollama is not None and ollama.poll() is None else None,
                    "listening": listening(11434),
                    "url": "http://127.0.0.1:11434/",
                },
            })
            time.sleep(2)
    finally:
        for child in children.values():
            stop_child(child)
            close_logs(child)
        if ollama is not None:
            stop_child(ollama)
            close_logs(ollama)
        write_json(STATE, {
            "status": "STOPPED",
            "supervisor_engine": "PYTHONW_MULTI_SERVICE",
            "supervisor_pid": os.getpid(),
            "stopped_at": now(),
            "restarts": restarts,
        })
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except BaseException as exc:
        write_json(RECEIPTS / "ECOSYSTEM_SUPERVISOR_FATAL.json", {
            "status": "FATAL",
            "supervisor_pid": os.getpid(),
            "at": now(),
            "error": f"{type(exc).__name__}: {exc}",
        })
        raise
