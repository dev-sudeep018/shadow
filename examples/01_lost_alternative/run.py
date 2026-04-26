"""
example 01 — the lost alternative.

simulates a real build session: a function written, refined, abandoned for a
"better" approach, and finally returned to. without shadow, the original
version would be gone forever — only `git diff` of the final state remains,
and only after a commit.

with shadow: every state is preserved, the abandonment is classified as
`prune`, and the eventual return is classified as `revert`.

run this once. then look:

    shadow show demo.py
    shadow alts demo.py
    shadow diff demo.py 1 4
    shadow restore demo.py 5   # bring back the regex version
"""
from __future__ import annotations

import pathlib
import time

from shadow.store import open_store, record_event, shadow_path_for

target = pathlib.Path(__file__).parent / "demo.py"

# (content, intent, seconds since previous save)
TIMELINE = [
    ("# starting fresh — a CSV-line parser\n", "create", 0),
    (
        "def parse(s):\n"
        "    # v1: split-based\n"
        "    return s.split(',')\n",
        "extend", 12,
    ),
    (
        "def parse(s):\n"
        "    # v1 with stripping\n"
        "    return [x.strip() for x in s.split(',')]\n",
        "refine", 90,
    ),
    (
        "# trying a different approach — what if commas can appear inside quotes?\n",
        "prune", 240,
    ),
    (
        "import re\n"
        "def parse(s):\n"
        "    # v2: regex, handles quoted commas\n"
        '    return re.findall(r\'"[^"]*"|[^,]+\', s)\n',
        "rewrite", 280,
    ),
    (
        "import re\n"
        "def parse(s):\n"
        "    # v2 refined — strip whitespace from each match\n"
        '    return [m.strip() for m in re.findall(r\'"[^"]*"|[^,]+\', s)]\n',
        "refine", 360,
    ),
    (
        "# wait — the regex version is slow and the quoted-comma case never came up.\n"
        "# the v1 was simpler and faster. revert.\n",
        "prune", 720,
    ),
    (
        "def parse(s):\n"
        "    # v1 with stripping\n"
        "    return [x.strip() for x in s.split(',')]\n",
        "revert", 740,
    ),
]


def main():
    sp = shadow_path_for(target)
    if sp.exists():
        sp.unlink()

    base = time.time() - sum(dt for _, _, dt in TIMELINE) - 5
    conn = open_store(target)
    cum = 0.0
    for content, intent, dt in TIMELINE:
        cum += dt
        record_event(
            conn, target, "save",
            content=content, intent=intent,
            meta={"dt": dt}, ts=base + cum,
        )
    target.write_text(TIMELINE[-1][0], encoding="utf-8")
    conn.close()

    print(f"simulated build session of {len(TIMELINE)} states recorded.")
    print()
    print("now run:")
    print(f"  shadow show {target.relative_to(pathlib.Path.cwd()) if target.is_relative_to(pathlib.Path.cwd()) else target}")
    print(f"  shadow alts {target.relative_to(pathlib.Path.cwd()) if target.is_relative_to(pathlib.Path.cwd()) else target}")
    print()
    print("notice: the regex version (state #4 / #5) lives only in the shadow now.")
    print("the file on disk has reverted. but the abandoned self is preserved,")
    print("recoverable, classifiable, shareable.")


if __name__ == "__main__":
    main()
