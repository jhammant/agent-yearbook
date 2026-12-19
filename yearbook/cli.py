"""Command line entry point for Agent Yearbook."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfoNotFoundError

from . import __version__
from .agents import READERS, Seen, scan_agent
from .book import SOURCES, Book
from .demo import sample
from .gitstats import scan_git
from .imports import chats, events, gemini, lmstudio
from .merge import from_files
from .opencode import opencode
from .render import render
from .streams import BAD_DATA, read_file, walk

NATIVE = [*READERS, "gemini", "opencode", "lmstudio"]


def defaults(home):
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR", home / ".claude"))
    codex = Path(os.environ.get("CODEX_HOME", home / ".codex"))
    data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
    return {
        "claude": [
            claude / "projects",
            claude / "session-backup/claude",
            claude / "history.jsonl",
            claude / "stats-cache.json",
        ],
        "codex": [codex / "sessions", codex / "archived_sessions", codex / "history.jsonl"],
        "kimi": [home / ".kimi-code/sessions", home / ".kimi/sessions"],
        "opencode": [data / "opencode/opencode.db"],
        "gemini": [home / ".gemini/tmp"],
        "copilot": [home / ".copilot/session-state"],
        "openclaw": [home / ".openclaw/agents"],
        "pi": [home / ".pi/agent/sessions"],
        "aider": [home / ".aider.chat.history.md"],
        "cowork": [home / "Library/Application Support/Claude/local-agent-mode-sessions"],
        "lmstudio": [home / ".lmstudio/conversations"],
    }


def directory(value):
    return Path(value).expanduser().absolute()


def parser():
    p = argparse.ArgumentParser(
        prog="agent-yearbook",
        description="Create an offline, illustrated year in AI development.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("--year", type=int, default=datetime.now().year, help="Calendar year")
    p.add_argument(
        "--tz",
        metavar="ZONE",
        help="IANA time zone, e.g. Europe/London. Defaults to system local time",
    )
    p.add_argument(
        "--demo", action="store_true", help="Use only synthetic data. Reads no personal history"
    )
    p.add_argument("--no-discover", action="store_true", help="Read only explicit inputs")
    p.add_argument(
        "--only",
        choices=NATIVE,
        action="append",
        help="Limit auto-discovery. Repeat for more sources",
    )
    p.add_argument(
        "--source",
        metavar="NAME=PATH",
        action="append",
        default=[],
        help="Extra native file or directory. Names include " + ", ".join(NATIVE),
    )
    p.add_argument(
        "--chat",
        metavar="PATH",
        type=directory,
        action="append",
        default=[],
        help="ChatGPT, Claude or Open WebUI export. Accepts ZIP, JSON or a directory",
    )
    p.add_argument(
        "--events",
        metavar="PATH",
        type=directory,
        action="append",
        default=[],
        help="Usage JSONL, JSON or Ollama responses. Repeatable",
    )
    p.add_argument(
        "--git",
        type=directory,
        metavar="DIR",
        action="append",
        default=[],
        help="Include a trusted local Git repository or parent folder. Repeatable",
    )
    p.add_argument("--depth", metavar="N", type=int, default=2, help="Git discovery depth, 0 to 6")
    p.add_argument(
        "--author",
        metavar="EMAIL_OR_NAME",
        action="append",
        default=[],
        help="Exact Git author email or name. Replaces repo email lookup. Repeatable",
    )
    p.add_argument(
        "-o",
        "--output",
        type=directory,
        metavar="FILE.html",
        help="Destination, defaults to yearbook-YEAR.html",
    )
    p.add_argument(
        "--merge",
        type=directory,
        metavar="FILE.json",
        action="append",
        default=[],
        help="Merge a separate Agent Yearbook aggregate export. Disables discovery. Repeatable",
    )
    p.add_argument("--json", type=directory, metavar="FILE.json", help="Also write aggregate data")
    p.add_argument(
        "--open", action="store_true", help="Open the local report in your default browser"
    )
    p.add_argument("--force", action="store_true", help="Replace existing output files")
    p.add_argument("--quiet", action="store_true", help="Hide progress messages")
    return p


def inputs(args, p):
    native = {} if args.no_discover or args.demo or args.merge else defaults(Path.home())
    if args.only and (args.no_discover or args.merge):
        p.error("--only needs auto-discovery")
    if args.only:
        native = {k: v for k, v in native.items() if k in args.only}
    explicit = args.git + args.chat + args.events + args.merge
    for spec in args.source:
        name, _, raw = spec.partition("=")
        if name not in NATIVE or not raw:
            p.error("Use --source NAME=PATH with a supported native reader. See --help.")
        path = directory(raw)
        native.setdefault(name, []).append(path)
        explicit.append(path)
    if args.demo and (explicit or args.only or args.author):
        p.error("--demo cannot be combined with personal data sources")
    if args.author and not args.git:
        p.error("--author needs --git")
    if any(not f.exists() or f.is_symlink() for f in explicit):
        p.error("An explicit input is missing or is a symlink")
    if any(not f.is_dir() for f in args.git) or any(not f.is_file() for f in args.events):
        p.error("--git expects directories and --events expects files")
    if any(f in (args.output, args.json) for f in explicit):
        p.error("Choose different input and output files")
    return {
        name: list(dict.fromkeys(f for f in roots if f.exists() and not f.is_symlink()))
        for name, roots in native.items()
    }


def collect(book, native, args):
    last_update = time.monotonic()

    def report_progress(source, count):
        nonlocal last_update
        now = time.monotonic()
        if now - last_update >= 30:
            print(f"  {SOURCES[source]} · {count:,} files read", file=sys.stderr, flush=True)
            last_update = now

    def progress(name):
        nonlocal last_update
        last_update = time.monotonic()
        if not args.quiet:
            print(f"Reading {name}…", file=sys.stderr, flush=True)

    for name, roots in native.items():
        if not roots:
            continue
        progress(SOURCES[name])
        if name in READERS:
            scan_agent(book, name, roots, progress=None if args.quiet else report_progress)
        elif name == "opencode":
            for root in roots:
                opencode(root / "opencode.db" if root.is_dir() else root, book)
        else:
            seen = Seen()
            for root in roots:
                for path in walk(root, book):
                    if path.suffix != ".json":
                        continue
                    if name == "gemini" and path != root and path.parent.name != "chats":
                        continue
                    read_file(book, name, path, gemini if name == "gemini" else lmstudio, seen)
    seen = Seen()
    for path in dict.fromkeys(args.chat):
        progress("chat export")
        try:
            chats(path, book, seen)
        except BAD_DATA:
            book.problems["Unreadable chat exports"] += 1
    seen = Seen()
    for path in dict.fromkeys(args.events):
        progress("usage events")
        try:
            events(path, book, seen)
        except BAD_DATA:
            book.problems["Unreadable event files"] += 1
    if args.git:
        progress("local Git histories")
        scan_git(book, args.git, args.depth, args.author)
    return book.report()


def save(target, text, force):
    target.parent.mkdir(parents=True, exist_ok=True)
    # Temp files are private from creation. Publish only complete reports.
    fd, name = tempfile.mkstemp(dir=target.parent, prefix=".yearbook-")
    tmp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        if force:
            tmp.replace(target)
        else:
            os.link(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if not 1970 <= args.year <= 9998 or not 0 <= args.depth <= 6:
        p.error("Choose a year from 1970 to 9998 and Git depth from 0 to 6")
    if args.output is None:
        args.output = Path.cwd() / f"yearbook-{'demo-' if args.demo else ''}{args.year}.html"
    for target, suffix in ((args.output, ".html"), (args.json, ".json")):
        if target is None:
            continue
        if target.suffix.lower() != suffix or target.is_symlink() or target.is_dir():
            p.error(f"Choose a regular {suffix} output path")
        if target.exists() and not args.force:
            p.error("Output already exists. Choose a different filename or pass --force.")
    native = inputs(args, p)
    if args.demo:
        report = sample(args.year)
    else:
        try:
            book = Book(args.year, args.tz)
        except (ZoneInfoNotFoundError, ValueError):
            p.error("Unknown time zone. Use a locally available IANA zone or omit --tz.")
        report = collect(book, native, args)
        if args.merge:
            try:
                report = from_files(args.merge, book, report)
            except BAD_DATA:
                p.error(
                    "Merge requires distinct, valid non-demo reports with the same year and zone, and at most one Git history."
                )
    for warning, count in report["warnings"].items():
        print(f"{warning} ({count:,})", file=sys.stderr)
    t = report["total"]
    if not t["sessions"] and not t["agents"] and not (report["git"] or {}).get("commits"):
        print(
            f"No activity found for {args.year}. Try --year, --chat, --events, --source or --demo.",
            file=sys.stderr,
        )
        return 1
    try:
        save(args.output, render(report), args.force)
        if args.json:
            save(args.json, json.dumps(report, indent=2) + "\n", args.force)
    except OSError:
        print(
            "Could not write all output files. Check the destination and permissions.",
            file=sys.stderr,
        )
        return 1
    sessions = "session" if t["sessions"] == 1 else "sessions"
    agents = "subagent" if t["agents"] == 1 else "subagents"
    tokens = f"{t['tokens']:,} recorded tokens" if t["tokens"] else "no recorded token totals"
    print(f"{t['sessions']:,} {sessions}, {t['agents']:,} {agents}, {tokens}")
    print(f"Saved {args.output}")
    if args.open:
        webbrowser.open(args.output.as_uri())
    return 0
