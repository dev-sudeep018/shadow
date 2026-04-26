"""The viewer — make the negative space visible."""
from __future__ import annotations

import datetime
import difflib
import pathlib
import sys
from typing import Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from .store import fetch_events, open_store


def _console() -> Console:
    # On Windows, bypass legacy console API and emit ANSI to a UTF-8 stdout.
    if sys.platform == "win32":
        return Console(legacy_windows=False, force_terminal=True)
    return Console()


INTENT_COLORS = {
    "create":  "bright_green",
    "extend":  "green",
    "refine":  "cyan",
    "edit":    "blue",
    "prune":   "yellow",
    "rewrite": "magenta",
    "burst":   "bright_yellow",
    "revert":  "red",
    "return":  "bright_blue",
    "noop":    "dim",
    "ingest":  "white",
}

INTENT_GLYPHS = {
    "create":  "✦",
    "extend":  "+",
    "refine":  "·",
    "edit":    "~",
    "prune":   "−",
    "rewrite": "↻",
    "burst":   "⚡",
    "revert":  "↺",
    "return":  "◐",
    "noop":    " ",
    "ingest":  "▣",
}


def _lang_for(p: pathlib.Path) -> str:
    ext = pathlib.Path(p).suffix.lstrip(".") or "text"
    aliases = {"py": "python", "js": "javascript", "ts": "typescript", "rs": "rust",
               "md": "markdown", "yml": "yaml"}
    return aliases.get(ext, ext)


def _span(events) -> str:
    if len(events) < 2:
        return "—"
    span = events[-1][2] - events[0][2]
    if span < 60:
        return f"{int(span)}s"
    if span < 3600:
        return f"{int(span / 60)}m"
    if span < 86400:
        return f"{span / 3600:.1f}h"
    return f"{span / 86400:.1f}d"


def _ts(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def show(target: pathlib.Path) -> None:
    console = _console()
    conn = open_store(target)
    events = fetch_events(conn, file=pathlib.Path(target).resolve())
    if not events:
        console.print(f"[dim]no shadow yet for {target}[/]")
        return

    console.print()
    console.rule(f"[bold]shadow of[/]  [cyan]{pathlib.Path(target).name}[/]")
    console.print(
        f"[dim]{len(events)} states recorded over {_span(events)} — "
        f"shadow lives at [/][dim italic]{conn.execute('PRAGMA database_list').fetchall()[0][2]}[/]\n"
    )

    table = Table(
        box=box.SIMPLE_HEAVY,
        show_header=True,
        header_style="bold dim",
        show_edge=False,
        pad_edge=False,
    )
    table.add_column("#", style="dim", width=4)
    table.add_column("when", style="dim")
    table.add_column("intent", width=12)
    table.add_column("size", justify="right", width=8)
    table.add_column("Δ", justify="right", width=8)
    table.add_column("preview")

    prev_size = 0
    for i, e in enumerate(events):
        eid, file, ts, kind, h, content, size, intent, meta = e
        delta = size - prev_size
        delta_s = f"{delta:+d}" if i > 0 else ""
        glyph = INTENT_GLYPHS.get(intent, "?")
        color = INTENT_COLORS.get(intent, "white")
        preview = (content or "")[:60].replace("\n", "↵ ")
        if content and len(content) > 60:
            preview += "…"
        table.add_row(
            f"{i:03d}",
            _ts(ts),
            f"[{color}]{glyph} {intent}[/]",
            str(size),
            f"[{'green' if delta >= 0 else 'red'}]{delta_s}[/]",
            f"[dim]{preview}[/]",
        )
        prev_size = size

    console.print(table)

    # heatmap line — visual signature of the build
    console.print()
    console.rule("[bold dim]intent signature[/]", style="dim")
    bar = ""
    for e in events:
        intent = e[7] or "noop"
        bar += f"[{INTENT_COLORS.get(intent, 'white')}]{INTENT_GLYPHS.get(intent, '?')}[/]"
    console.print(bar)

    # tally
    console.print()
    counts: dict[str, int] = {}
    for e in events:
        counts[e[7] or "noop"] = counts.get(e[7] or "noop", 0) + 1
    grid = Table.grid(padding=(0, 2))
    grid.add_column()
    grid.add_column(justify="right")
    for intent, n in sorted(counts.items(), key=lambda x: -x[1]):
        color = INTENT_COLORS.get(intent, "white")
        glyph = INTENT_GLYPHS.get(intent, "?")
        grid.add_row(f"[{color}]{glyph} {intent}[/]", f"[dim]{n}[/]")
    console.print(Panel(grid, title="[dim]intents observed[/]", border_style="dim", expand=False))


def alternatives(target: pathlib.Path, last_n: int = 10) -> None:
    """Show abandoned alternatives — states that existed but were replaced."""
    console = _console()
    conn = open_store(target)
    events = fetch_events(conn, file=pathlib.Path(target).resolve())
    if not events:
        console.print(f"[dim]no shadow yet for {target}[/]")
        return

    current = events[-1][5] or ""
    seen_hashes = set()
    abandoned = []
    for e in events[:-1]:
        h = e[4]
        if h and h not in seen_hashes and (e[5] or "") != current:
            seen_hashes.add(h)
            abandoned.append(e)

    console.print()
    console.rule(
        f"[bold]{len(abandoned)} abandoned alternatives[/] of [cyan]{pathlib.Path(target).name}[/]"
    )
    console.print(
        "[dim italic]these are the lost selves of the artifact — versions that existed and were unmade[/]\n"
    )

    if not abandoned:
        console.print("[dim]none — every state still lives, or shadow is empty[/]")
        return

    lang = _lang_for(target)
    for e in abandoned[-last_n:]:
        eid, file, ts, kind, h, content, size, intent, meta = e
        color = INTENT_COLORS.get(intent, "white")
        glyph = INTENT_GLYPHS.get(intent, "?")
        title = f"#{eid:>4}  [{color}]{glyph} {intent}[/]  [dim]{_ts(ts)}  {size}b[/]"
        body = (content or "")[:1200]
        if content and len(content) > 1200:
            body += "\n…"
        console.print(
            Panel(
                Syntax(body, lang, theme="monokai", line_numbers=False, word_wrap=True),
                title=title,
                title_align="left",
                border_style="dim",
            )
        )


def diff(target: pathlib.Path, a: int, b: int) -> None:
    console = _console()
    conn = open_store(target)
    events = fetch_events(conn, file=pathlib.Path(target).resolve())
    if a < 0 or b < 0 or a >= len(events) or b >= len(events):
        console.print(f"[red]index out of range — shadow has {len(events)} states[/]")
        return
    ca = events[a][5] or ""
    cb = events[b][5] or ""
    d = list(
        difflib.unified_diff(
            ca.splitlines(keepends=True),
            cb.splitlines(keepends=True),
            fromfile=f"#{a:03d}  ({events[a][7]})",
            tofile=f"#{b:03d}  ({events[b][7]})",
        )
    )
    if not d:
        console.print(f"[dim]states #{a} and #{b} are identical[/]")
        return
    console.print(Syntax("".join(d), "diff", theme="monokai"))


def restore(target: pathlib.Path, n: int) -> None:
    console = _console()
    conn = open_store(target)
    events = fetch_events(conn, file=pathlib.Path(target).resolve())
    if n < 0 or n >= len(events):
        console.print(f"[red]index out of range — shadow has {len(events)} states[/]")
        return
    pathlib.Path(target).write_text(events[n][5] or "", encoding="utf-8")
    console.print(
        f"[green]restored[/] [cyan]{pathlib.Path(target).name}[/] "
        f"[dim]to state #{n} ({events[n][7]} @ {_ts(events[n][2])})[/]"
    )


def state(target: pathlib.Path, n: int) -> None:
    """Print the full content of state #n."""
    console = _console()
    conn = open_store(target)
    events = fetch_events(conn, file=pathlib.Path(target).resolve())
    if n < 0 or n >= len(events):
        console.print(f"[red]index out of range — shadow has {len(events)} states[/]")
        return
    e = events[n]
    intent = e[7]
    color = INTENT_COLORS.get(intent, "white")
    glyph = INTENT_GLYPHS.get(intent, "?")
    title = f"#{n:03d}  [{color}]{glyph} {intent}[/]  [dim]{_ts(e[2])}  {e[6]}b[/]"
    console.print(
        Panel(
            Syntax(e[5] or "", _lang_for(target), theme="monokai", line_numbers=True),
            title=title,
            title_align="left",
            border_style="dim",
        )
    )
