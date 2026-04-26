# shadow

> **every artifact deserves a shadow.**

Every act of building destroys information that should have been kept.

The artifact is the answer. The **search-shape** that produced it is destroyed the moment the file is saved. The deleted lines. The function you wrote, deleted, and never realized was the right one. The order in which the structure was discovered. The names you tried for ten minutes before settling. Every builder leaves a trail of light and dark — and only the light is preserved.

`shadow` preserves the dark.

---

## the conservation law nothing has ever respected

In physics, information is conserved. In building, information is destroyed every save.

A finished artifact is the **terminal node** of a search performed in mental space. The search has a shape: branches explored, dead-ends mapped, gradients felt, certainties earned. That shape is the most compressed signature of your intelligence on that problem. It teaches *how to build*, not just *what was built*.

Editors have undo stacks. They are volatile, opaque, single-session, lost the moment you close the file. Version control tracks committed states — the 99% of states between commits is destroyed. IDE local history is non-portable, non-structured, non-shareable, time-limited.

Nobody has ever treated **the trace of building** as a first-class artifact, peer to the artifact itself, with its own format, its own viewer, its own grammar.

Shadow is that.

---

## what it does

A small daemon that sits beside any directory and writes a `.shadow` file next to every artifact you edit. The shadow records every state the artifact passes through, automatically classified by intent:

| intent  | meaning |
|---------|---------|
| ✦ create  | first existence |
| + extend  | meaningful addition |
| · refine  | small surgical change |
| ~ edit    | mid-size revision |
| − prune   | content significantly removed |
| ↻ rewrite | mostly different content |
| ⚡ burst  | rapid expansion (paste / fast typing) |
| ↺ revert  | returned to a state seen before |
| ◐ return  | came back after a long pause |

No AI. No cloud. No account. The signal is in the keystrokes themselves.

---

## five-minute experience

```bash
git clone https://github.com/dev-sudeep018/shadow
cd shadow
pip install -e .
```

In one terminal:
```bash
shadow watch ./examples
```

In another, edit any file in `./examples`. Save. Save again. Delete some lines. Save. Add them back. Save.

Now look:
```bash
shadow show examples/01_lost_alternative/demo.py
```

You see every state, classified by intent, with timing, deltas, previews, and a one-line **intent signature** of the entire build.

```bash
shadow alts examples/01_lost_alternative/demo.py
```

You see every version that existed and was replaced — the **abandoned alternatives**, the lost selves of the artifact.

```bash
shadow diff examples/01_lost_alternative/demo.py 1 4
shadow restore examples/01_lost_alternative/demo.py 5
```

Step backward through your search-shape. Pick a different fork. Bring back what you almost lost.

---

## examples

### `examples/01_lost_alternative/`

A real build session: a function written, refined, abandoned for a "better" version, and finally returned to. Without shadow, the abandoned regex version is gone the moment the file is saved over. With shadow, it lives in the negative space — automatically classified, queryable, restorable, shareable.

```bash
cd examples/01_lost_alternative
python run.py
shadow show demo.py
shadow alts demo.py
```

### `examples/02_teaching_shadow/`

A senior writing binary search. They don't write it linearly: they write a linear scan first, realize it isn't binary search, rewrite, then refine for overflow safety. The final file teaches the answer. The shadow teaches *how a senior searches*.

```bash
cd examples/02_teaching_shadow
python build.py
shadow show binary_search.py
shadow alts binary_search.py
shadow diff binary_search.py 2 4
```

---

## what shadow is for

- **Recover what you almost lost.** The function you replaced an hour ago. The paragraph you regret deleting. The version that was actually right.
- **See the shape of your building.** Where you explored. Where you committed. Where you reverted. The intent signature is a fingerprint of your work session.
- **Teach by shipping the search.** A junior reading your shadow learns *how you think*, not just what you wrote. Ship the shadow with the artifact.
- **Audit your own thinking.** Notice you keep refining the same function — maybe it's the wrong abstraction. Notice you commit too fast — maybe you're skipping exploration.
- **Universal.** Works on any text file. Code. Prose. Lyrics. Lecture notes. Plaintext music score. Markdown architecture sketch. Anything iteratively shaped.

---

## what shadow is not

- not a code reviewer, linter, or score
- not a productivity tool or task manager  
- not an AI assistant
- not a cloud service
- not a plugin for any editor
- not a learning platform

It is a **substrate**. A peer to the artifact.

---

## design

```
shadow watch ./project       # captures saves, writes .shadow files
shadow show <file>           # display the timeline + intent signature
shadow alts <file>           # show abandoned alternatives
shadow diff <file> a b       # diff two states from the shadow
shadow restore <file> n      # restore the file to state #n
shadow state <file> n        # print the full content of state #n
shadow ingest <file>         # capture current state as the first event
```

Each `.shadow` file is a SQLite database. Portable. Greppable. Inspectable with any sqlite tool. The format is documented and stable.

```
shadow/
├── shadow/
│   ├── store.py     # SQLite event store
│   ├── intent.py    # heuristic intent classifier
│   ├── watcher.py   # filesystem watcher
│   ├── viewer.py    # rich terminal viewer
│   └── cli.py       # command-line interface
├── examples/
│   ├── 01_lost_alternative/
│   └── 02_teaching_shadow/
└── pyproject.toml
```

Python 3.9+. Two dependencies: `watchdog`, `rich`. No GPU. No cloud. No account. No telemetry. Forever.

---

## the idea, plainly

Every artifact you have ever created is the terminal node of a search you performed in mental space. The search has a shape. That shape is the most compressed signature of your intelligence on that problem.

For the entire history of software, that shape has been destroyed the moment the artifact is saved.

It does not have to be. The signal is already in your keystrokes. Editors have always had it. Nobody assembled it into a first-class peer of the artifact.

Now somebody has.

---

## license

MIT — yours forever.
