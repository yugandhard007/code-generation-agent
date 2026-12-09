"""Pull code out of a model reply.

The original starter only stripped a fence when the reply *started* with three
backticks. Replies that open with a sentence ("Here is the code:") or carry two
blocks slipped through and produced files that did not parse. This module finds
fenced blocks anywhere and picks the best one.
"""

from __future__ import annotations

import re

_FENCE = re.compile(r"```[ \t]*([\w+#.-]*)[^\n]*\n(.*?)(?:```|\Z)", re.DOTALL)

_ALIASES = {
    "py": "python", "python3": "python", "js": "javascript", "node": "javascript",
    "ts": "typescript", "sh": "bash", "shell": "bash", "c++": "cpp", "cs": "csharp",
    "golang": "go", "rs": "rust", "kt": "kotlin",
}


def normalise_language(name: str) -> str:
    name = (name or "").strip().lower()
    return _ALIASES.get(name, name)


def extract_code(reply: str, language: str | None = None) -> str:
    """Return the code in ``reply``.

    * No fence: the whole reply, trimmed.
    * Fences: prefer blocks tagged with ``language``; among candidates keep the longest.
    """
    blocks = [(normalise_language(tag), body) for tag, body in _FENCE.findall(reply)]
    if not blocks:
        return reply.strip()
    wanted = normalise_language(language or "")
    tagged = [body for tag, body in blocks if wanted and tag == wanted]
    candidates = tagged or [body for _, body in blocks]
    return max(candidates, key=len).strip()
