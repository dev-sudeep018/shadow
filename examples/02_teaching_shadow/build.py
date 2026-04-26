"""
example 02 — the teaching shadow.

a senior writes binary search. they don't write it linearly. they write a
linear scan first, realize it isn't binary search, rewrite, then refine for
overflow safety. the *path* of that thinking is what teaches the junior.

a junior who reads the final file learns the answer.
a junior who reads the shadow learns *how a senior searches*.

run this once, then:

    shadow show binary_search.py
    shadow alts binary_search.py
    shadow diff binary_search.py 2 4
"""
from __future__ import annotations

import pathlib
import time

from shadow.store import open_store, record_event, shadow_path_for

target = pathlib.Path(__file__).parent / "binary_search.py"

TIMELINE = [
    ("# binary search\n", "create", 0),
    (
        "# binary search\n"
        "def bsearch(arr, x):\n"
        "    pass\n",
        "extend", 8,
    ),
    (
        "# binary search\n"
        "def bsearch(arr, x):\n"
        "    for i, v in enumerate(arr):\n"
        "        if v == x:\n"
        "            return i\n"
        "    return -1\n",
        "extend", 35,
    ),
    (
        "# binary search — wait, that's a linear scan. start over.\n",
        "prune", 70,
    ),
    (
        "# binary search\n"
        "def bsearch(arr, x):\n"
        "    lo, hi = 0, len(arr)\n"
        "    while lo < hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if arr[mid] == x:\n"
        "            return mid\n"
        "        if arr[mid] < x:\n"
        "            lo = mid + 1\n"
        "        else:\n"
        "            hi = mid\n"
        "    return -1\n",
        "rewrite", 140,
    ),
    (
        "# binary search — overflow-safe midpoint\n"
        "def bsearch(arr, x):\n"
        "    lo, hi = 0, len(arr)\n"
        "    while lo < hi:\n"
        "        mid = lo + (hi - lo) // 2\n"
        "        if arr[mid] == x:\n"
        "            return mid\n"
        "        if arr[mid] < x:\n"
        "            lo = mid + 1\n"
        "        else:\n"
        "            hi = mid\n"
        "    return -1\n",
        "refine", 240,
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

    print(f"synthesized teaching shadow of {len(TIMELINE)} states.")
    print()
    print("the file on disk shows the final binary search.")
    print("the shadow shows the *thinking* — the linear-scan dead end,")
    print("the rewrite, the refinement for overflow safety.")
    print()
    print("now run:")
    print("  shadow show binary_search.py")
    print("  shadow alts binary_search.py")
    print("  shadow diff binary_search.py 2 4")


if __name__ == "__main__":
    main()
