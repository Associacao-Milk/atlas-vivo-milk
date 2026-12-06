from __future__ import annotations
import hashlib
from pathlib import Path

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            h.update(b)
    return h.hexdigest()

def verify(before, after):
    return {
      "decision":"PASS" if before==after else "REQUEST_REVIEW",
      "byte_identical":before==after
    }
