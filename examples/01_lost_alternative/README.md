# 01 — the lost alternative

A function is written. Refined. Replaced with a more sophisticated version. The replacement is itself refined. Then — after some thought — the builder realizes the first version was correct, and reverts.

Without shadow, the second version is gone the moment the file is saved over. Maybe a `git stash` if you remembered. Probably not.

With shadow, every state is preserved. The abandonment is automatically classified as `prune`. The return is automatically classified as `revert`. The lost regex version remains accessible, restorable, sharable.

```
python run.py
shadow show demo.py
shadow alts demo.py
shadow diff demo.py 1 4
shadow restore demo.py 5
```

The point is not that you might want to undo. Editors already do undo.

The point is that the **abandoned self of the artifact** is now a first-class object — visible, addressable, classified, queryable, persistent across sessions, portable across machines, shareable with your collaborators.

Nothing has ever made this real before.
