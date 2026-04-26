# 02 — the teaching shadow

A senior writes binary search. They don't write it linearly. They write a linear scan first by reflex, realize it isn't binary search, rewrite, then refine for overflow safety.

The final file teaches the junior **the answer**.
The shadow teaches the junior **how a senior searches**.

```
python build.py
shadow show binary_search.py
shadow alts binary_search.py
shadow diff binary_search.py 2 4
```

This is the part that has been missing from every codebase ever shipped: the **provenance of taste**. Why is `mid = lo + (hi - lo) // 2` instead of `(lo + hi) // 2`? The shadow shows the moment the change happened, classifies it as `refine`, and lets the junior diff between the two states. The reasoning travels with the artifact, visible, queryable, free.

Ship the shadow with the code. Future maintainers no longer inherit only the result. They inherit the search.
