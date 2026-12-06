from __future__ import annotations

def assess(observer_seconds, absolute_budget_seconds=0.25):
    x=float(observer_seconds)
    limit=float(absolute_budget_seconds)
    return {
      "decision":"PASS" if x<=limit else "REQUEST_REVIEW",
      "observer_seconds":x,
      "budget_seconds":limit,
      "production_authority":False
    }
