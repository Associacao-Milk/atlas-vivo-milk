from __future__ import annotations

def preserve_views(views: list[dict]) -> dict:
    """
    Does not average incompatible views.
    Groups by explicit epistemic/cultural/context labels and preserves dissent.
    """
    groups = {}
    for view in views or []:
        key = (
            str(view.get("community") or "UNSPECIFIED"),
            str(view.get("epistemic_position") or "UNSPECIFIED"),
            str(view.get("temporal_context") or "UNSPECIFIED"),
        )
        groups.setdefault(key, []).append(view)

    return {
        "schema": "milk.plurality_preservation.v1",
        "group_count": len(groups),
        "flattened": False,
        "groups": [
            {
                "community": k[0],
                "epistemic_position": k[1],
                "temporal_context": k[2],
                "views": v,
            }
            for k, v in groups.items()
        ],
    }
