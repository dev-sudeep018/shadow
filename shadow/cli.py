"""shadow CLI — every artifact deserves a shadow."""
from __future__ import annotations

import argparse
import os
import pathlib
import sys
import time

# encourage utf-8 on Windows so unicode glyphs round-trip cleanly
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from rich.console import Console

from . import store, viewer, watcher

DEFAULT_PATTERNS = [
    "*.py", "*.md", "*.txt", "*.rst",
    "*.js", "*.ts", "*.tsx", "*.jsx",
    "*.rs", "*.go", "*.java", "*.kt",
    "*.c", "*.cpp", "*.cc", "*.h", "*.hpp",
    "*.html", "*.css", "*.scss",
    "*.json", "*.yaml", "*.yml", "*.toml",
    "*.sh", "*.bash", "*.zsh", "*.ps1",
    "*.lua", "*.rb", "*.php", "*.swift",
    "*.tex", "*.bib",
]


def main() -> None:
    p = argparse.ArgumentParser(
        prog="shadow",
        description="every artifact deserves a shadow — preserve the negative space of how things are made",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    pw = sub.add_parser("watch", help="watch a directory and capture shadows of every save")
    pw.add_argument("path", nargs="?", default=".", help="directory to watch (default: .)")
    pw.add_argument("--patterns", nargs="*", default=DEFAULT_PATTERNS,
                    help="glob patterns to watch")
    pw.add_argument("--quiet", action="store_true", help="suppress per-save output")

    ps = sub.add_parser("show", help="display the shadow of a file as a timeline")
    ps.add_argument("file")

    pa = sub.add_parser("alts", help="show abandoned alternatives — versions of the file that were replaced")
    pa.add_argument("file")
    pa.add_argument("--last", type=int, default=10)

    pd = sub.add_parser("diff", help="diff two states from the shadow")
    pd.add_argument("file")
    pd.add_argument("a", type=int)
    pd.add_argument("b", type=int)

    pr = sub.add_parser("restore", help="restore the file to a prior state")
    pr.add_argument("file")
    pr.add_argument("n", type=int)

    pst = sub.add_parser("state", help="print the full content of state #n")
    pst.add_argument("file")
    pst.add_argument("n", type=int)

    pi = sub.add_parser("ingest", help="capture the current state of a file as the first shadow event")
    pi.add_argument("file")

    args = p.parse_args()
    if sys.platform == "win32":
        console = Console(legacy_windows=False, force_terminal=True)
    else:
        console = Console()

    if args.cmd == "watch":
        root = pathlib.Path(args.path).resolve()
        if not root.exists():
            console.print(f"[red]no such directory:[/] {root}")
            return
        console.print(
            f"[bold cyan]shadow[/] watching [yellow]{root}[/]  "
            f"[dim]({len(args.patterns)} patterns)[/]"
        )
        console.print("[dim]press Ctrl+C to stop[/]\n")

        # initial ingest of files that don't yet have a shadow event
        ingested = 0
        for pat in args.patterns:
            for f in root.rglob(pat):
                rel = f.relative_to(root)
                if any(part.startswith(".") for part in rel.parts):
                    continue
                if not f.is_file():
                    continue
                try:
                    content = f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                conn = store.open_store(f)
                if not store.fetch_events(conn, file=f, limit=1):
                    store.record_event(conn, f, "save", content=content, intent="ingest", meta={"dt": 0})
                    ingested += 1
                conn.close()
        if ingested:
            console.print(f"[dim]ingested {ingested} pre-existing files[/]\n")

        obs = watcher.watch(root, args.patterns, quiet=args.quiet)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            obs.stop()
            obs.join()
            console.print("\n[dim]shadow stopped[/]")

    elif args.cmd == "show":
        viewer.show(pathlib.Path(args.file))

    elif args.cmd == "alts":
        viewer.alternatives(pathlib.Path(args.file), last_n=args.last)

    elif args.cmd == "diff":
        viewer.diff(pathlib.Path(args.file), args.a, args.b)

    elif args.cmd == "restore":
        viewer.restore(pathlib.Path(args.file), args.n)

    elif args.cmd == "state":
        viewer.state(pathlib.Path(args.file), args.n)

    elif args.cmd == "ingest":
        f = pathlib.Path(args.file)
        if not f.exists():
            console.print(f"[red]no such file:[/] {f}")
            return
        content = f.read_text(encoding="utf-8", errors="replace")
        conn = store.open_store(f)
        store.record_event(conn, f, "save", content=content, intent="ingest", meta={})
        conn.close()
        console.print(f"[green]ingested[/] {f}")


if __name__ == "__main__":
    main()
