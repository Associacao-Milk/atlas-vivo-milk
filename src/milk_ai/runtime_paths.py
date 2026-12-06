from __future__ import annotations

from pathlib import Path
from typing import Union

_THIS_FILE = Path(__file__).resolve()
_PACKAGE_DIR = _THIS_FILE.parent
CANONICAL_ROOT = _THIS_FILE.parents[2]

_EXPECTED_PACKAGE_DIR = CANONICAL_ROOT / "src" / "milk_ai"
if _EXPECTED_PACKAGE_DIR.resolve() != _PACKAGE_DIR:
    raise RuntimeError(
        "MILK_CANONICAL_ROOT_RESOLUTION_FAILED:"
        f" package={_PACKAGE_DIR} expected={_EXPECTED_PACKAGE_DIR.resolve()}"
    )

def canonical_path(*parts: Union[str, Path]) -> Path:
    """Resolve a path inside the physical MILK canonical root."""
    candidate = CANONICAL_ROOT.joinpath(*(str(p) for p in parts)).resolve(strict=False)
    try:
        candidate.relative_to(CANONICAL_ROOT)
    except ValueError as exc:
        raise ValueError(f"MILK_PATH_ESCAPE_BLOCKED:{candidate}") from exc
    return candidate
