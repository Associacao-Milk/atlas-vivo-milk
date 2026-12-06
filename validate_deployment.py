from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> int:
    root = Path(os.environ["MILK_CANONICAL_ROOT"]).resolve()
    from milk_hypermultiaxial_audit import run_audit

    receipt = run_audit(root)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
