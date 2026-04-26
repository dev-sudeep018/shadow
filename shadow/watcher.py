"""Filesystem watcher — captures every save and writes to the shadow."""
from __future__ import annotations

import pathlib
import sys
import time
from typing import Iterable

from rich.console import Console
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .intent import classify
from .store import fetch_events, hashes_seen, open_store, record_event, shadow_path_for


def _make_console() -> Console:
    if sys.platform == "win32":
        return Console(legacy_windows=False, force_terminal=True)
    return Console()


_console = _make_console()


def _is_shadow_file(p: pathlib.Path) -> bool:
    return p.name.startswith(".") and p.name.endswith(".shadow")


def _is_hidden(p: pathlib.Path) -> bool:
    return any(part.startswith(".") and part not in (".",) for part in p.parts)


class ShadowHandler(FileSystemEventHandler):
    def __init__(self, root: pathlib.Path, patterns: Iterable[str], quiet: bool = False):
        self.root = root.resolve()
        self.patterns = list(patterns)
        self.quiet = quiet
        self.last_seen: dict[str, tuple[str, float]] = {}

    def _matches(self, p: pathlib.Path) -> bool:
        if _is_shadow_file(p):
            return False
        if _is_hidden(p.relative_to(self.root)) if p.is_relative_to(self.root) else False:
            return False
        # also skip if any path part is hidden (covers .git etc.)
        try:
            rel = p.relative_to(self.root)
        except ValueError:
            return False
        if any(part.startswith(".") for part in rel.parts):
            return False
        return any(p.match(pat) for pat in self.patterns)

    def _process(self, p: pathlib.Path) -> None:
        if not p.is_file() or not self._matches(p):
            return
        try:
            content = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            return

        key = str(p.resolve())
        prev_content, prev_ts = self.last_seen.get(key, (None, None))
        if content == prev_content:
            return

        now = time.time()
        dt = (now - prev_ts) if prev_ts else 0.0

        conn = open_store(p)

        # if no in-memory record, look back at disk
        if prev_content is None:
            prior = fetch_events(conn, file=p, limit=1)
            # we want the most recent — fetch all and take last
            prior_all = fetch_events(conn, file=p)
            if prior_all:
                prev_content = prior_all[-1][5]
                prev_ts = prior_all[-1][2]
                dt = now - prev_ts

        is_revert = False
        if content != prev_content:
            seen = hashes_seen(conn, p)
            import hashlib
            h = hashlib.sha1(content.encode("utf-8", errors="replace")).hexdigest()
            if h in seen:
                is_revert = True

        intent = classify(prev_content, content, dt, is_revert=is_revert)
        record_event(
            conn,
            p,
            "save",
            content=content,
            intent=intent,
            meta={"dt": round(dt, 2), "size_delta": len(content) - len(prev_content or "")},
        )
        conn.close()

        self.last_seen[key] = (content, now)

        if not self.quiet:
            delta = len(content) - len(prev_content or "")
            try:
                shown = p.relative_to(self.root)
            except ValueError:
                shown = p.name
            _console.print(
                f"[dim cyan]shadow[/] [bold green]{intent:>8}[/] {shown}  "
                f"[{'green' if delta >= 0 else 'red'}]{delta:+d}b[/]"
            )

    def on_modified(self, ev):
        if ev.is_directory:
            return
        self._process(pathlib.Path(ev.src_path))

    def on_created(self, ev):
        if ev.is_directory:
            return
        self._process(pathlib.Path(ev.src_path))


def watch(root: pathlib.Path, patterns: Iterable[str], quiet: bool = False) -> Observer:
    handler = ShadowHandler(root, patterns, quiet=quiet)
    obs = Observer()
    obs.schedule(handler, str(root), recursive=True)
    obs.start()
    return obs
