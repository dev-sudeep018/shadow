"""Heuristic intent classification.

Each save is a transition from a prior state to a new state. The shape of
that transition — its magnitude, its direction, its pause-before — reveals
the intent. No AI required: the signal is in the keystrokes themselves.
"""
from __future__ import annotations

import difflib
from typing import Optional


# canonical intents — each represents a different mode of building
INTENTS = [
    "create",   # first time the artifact exists
    "extend",   # added meaningful content
    "refine",   # small surgical change
    "edit",     # generic mid-size change
    "prune",    # significantly reduced size
    "rewrite",  # mostly different content
    "burst",    # rapid expansion (paste / fast typing)
    "revert",   # returned to a prior state
    "return",   # came back after a long pause
    "noop",     # no actual change
    "ingest",   # pre-existing content imported
]


def classify(
    prev_content: Optional[str],
    new_content: str,
    dt: float,
    is_revert: bool = False,
) -> str:
    """Classify the intent of a transition from prev_content to new_content.

    dt: seconds since the previous save for this file.
    is_revert: True if new_content matches a hash already seen.
    """
    if is_revert:
        return "revert"
    if prev_content is None:
        return "create"
    if new_content == prev_content:
        return "noop"

    sm = difflib.SequenceMatcher(None, prev_content, new_content)
    ratio = sm.ratio()
    size_delta = len(new_content) - len(prev_content)

    if dt > 600 and abs(size_delta) > 5:
        # came back after >10 minutes — flag as a return regardless of size
        # (refinements after a return are still meaningful re-engagements)
        return "return"

    if ratio < 0.4:
        return "rewrite"
    if size_delta < -50 and ratio < 0.95:
        return "prune"
    if size_delta > 200 and dt < 30:
        return "burst"
    if ratio > 0.95:
        return "refine"
    if size_delta > 0:
        return "extend"
    return "edit"
