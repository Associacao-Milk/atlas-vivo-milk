"""MILK authorship / attribution guard."""

from __future__ import annotations

import re

AI_OR_PLATFORM = re.compile(
    r"(mistral|openai|chatgpt|anthropic|claude|gemini|copilot|"
    r"microsoft|google\s+ai|meta\s+ai)",
    re.IGNORECASE,
)

COAUTHOR = re.compile(
    r"(?im)^\s*Co-Authored-By\s*:"
)

AUTHORSHIP_CONTEXT = re.compile(
    r"(?i)(author|authored|co-authored|generated\s+by)"
)


def audit_attribution(text: str) -> dict:
    violations = []

    if COAUTHOR.search(text):
        violations.append("coauthor_trailer_requires_explicit_human_authorization")

    for line in text.splitlines():
        if AUTHORSHIP_CONTEXT.search(line) and AI_OR_PLATFORM.search(line):
            violations.append(
                "ai_or_platform_present_in_authorship_context"
            )

    return {
        "ok": not violations,
        "violations": sorted(set(violations))
    }