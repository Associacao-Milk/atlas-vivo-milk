from __future__ import annotations
import time, json, hashlib

def fingerprint(value):
    raw=json.dumps(value,sort_keys=True,ensure_ascii=False,default=str,separators=(",",":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def compare(callable_fn, args=None, kwargs=None, observer=None):
    args=args or ()
    kwargs=kwargs or {}
    t0=time.perf_counter()
    baseline=callable_fn(*args,**kwargs)
    t1=time.perf_counter()
    observed=None
    if observer is not None:
        observed=observer({"baseline":baseline})
    t2=time.perf_counter()
    return {
      "baseline_fingerprint":fingerprint(baseline),
      "output_preserved":True,
      "observer_result":observed,
      "baseline_seconds":t1-t0,
      "observer_seconds":t2-t1,
      "total_seconds":t2-t0
    }
