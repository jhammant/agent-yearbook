"""Use local history as a fallback when full transcripts have expired."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from datetime import date

from .book import array, number, obj
from .streams import LINE_LIMIT, document, rows


def _supplement(book, source, events):
    """Keep detailed sessions intact. Add each missing thread and date only once."""
    recorded = {k for k, run in book.runs.items() if run.first and run.source == source}
    seen = set()
    for sid, timestamp, prompt in events:
        if not isinstance(sid, str) or not sid.strip():
            continue
        when = book.moment(timestamp)
        if when is None:
            book.problems["Missing or invalid timestamps"] += 1
            continue
        if when.year != book.year:
            continue
        key = (source, hash(sid), False)
        if key in recorded:
            # A resumed thread may have lost its older transcript. Only the
            # calendar needs a marker. No usage or turn is counted again.
            book.sources[source].days.setdefault(when.date().isoformat(), 1)
            continue
        marker = (key, when, prompt)
        if marker not in seen:
            seen.add(marker)
            book.add(book.run(source, sid), when, turns=int(prompt))


def input_history(path, book, source):
    def events():
        for row in rows(path, book):
            if source == "claude":
                text, sid, stamp = row.get("display"), row.get("sessionId"), row.get("timestamp")
            else:
                text, sid, stamp = row.get("text"), row.get("session_id"), row.get("ts")
            # Standalone client commands such as /help need no model interaction.
            if isinstance(text, str) and text.strip() and not text.lstrip().startswith("/"):
                yield sid, stamp, True

    _supplement(book, source, events())


def daily_stats(path, book):
    """Date labels have no session ids. Do not add counts or infer launches."""
    cache = obj(document(path))
    for row in array(cache.get("dailyActivity")):
        if not number(obj(row).get("messageCount")):
            continue
        key = row.get("date")
        try:
            day = date.fromisoformat(key)
        except (ValueError, TypeError):
            book.problems["Missing or invalid timestamps"] += 1
            continue
        if day.year == book.year and day.isoformat() == key:
            book.sources["claude"].days.setdefault(key, 1)


def claude_index(path, book):
    """Optional Claude History MCP index. Never select text, titles or paths."""
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        events = db.execute("""
            SELECT s.id, m.ts, m.role = 'user'
            FROM sessions s JOIN messages m ON m.session_sid = s.sid
            WHERE s.source = 'claude' AND s.is_subagent = 0
              AND s.id NOT LIKE 'agent-%' AND m.role IN ('user','assistant')
        """)
        _supplement(book, "claude", ((sid, stamp, bool(user)) for sid, stamp, user in events))


def aider(path, book, seen):
    """Aider Markdown records the start of a chat, without per-turn timestamps."""
    start = None
    with path.open("rb") as stream:
        while line := stream.readline(LINE_LIMIT + 1):
            if len(line) > LINE_LIMIT:
                while line and not line.endswith(b"\n"):
                    line = stream.readline(LINE_LIMIT)
                book.problems["Oversized records"] += 1
            elif line.startswith(b"# aider chat started at "):
                start = None
                match = re.fullmatch(rb"# aider chat started at ([0-9: .+T-]+)", line.strip())
                if match:
                    start = match[1].decode("ascii")
            elif start and line.startswith(b"#### ") and line[5:].strip():
                if not seen.duplicate("aider", start):
                    book.add(book.run("aider", start), start)
                start = None
