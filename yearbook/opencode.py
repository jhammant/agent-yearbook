"""OpenCode SQLite reader. The v2 migration can retain two copies of history."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from contextlib import closing

from .book import Usage, array, number, obj


def _tables(db):
    return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _messages(db, book, tables):
    covered = set()
    for messages, sessions, parts in (
        ("session_message", "session_v2", "session_part"),
        ("message", "session", "part"),
    ):
        if messages not in tables:
            continue
        modern = messages == "session_message"
        if sessions in tables:
            info = {
                sid: (parent, cwd)
                for sid, parent, cwd in db.execute(
                    f"SELECT id, parent_id, directory FROM {sessions}"
                )
            }
        else:
            info = {}
        tools = defaultdict(list)
        if parts in tables:
            where = "WHERE type='tool'" if modern else ""
            for mid, raw in db.execute(f"SELECT message_id,data FROM {parts} {where}"):
                try:
                    part = obj(json.loads(raw))
                except (TypeError, ValueError, RecursionError):
                    book.problems["Malformed OpenCode parts"] += 1
                    continue
                if part.get("type") == "tool":
                    tools[mid].append(part.get("tool") or part.get("name"))
        role = "type" if modern else "NULL"
        for sid, mid, created, raw, kind in db.execute(
            f"SELECT session_id,id,time_created,data,{role} FROM {messages}"
        ):
            if not modern and sid in covered:
                continue
            try:
                data = obj(json.loads(raw))
            except (TypeError, ValueError, RecursionError):
                book.problems["Malformed OpenCode messages"] += 1
                continue
            role = kind or data.get("role")
            if role not in ("user", "assistant"):
                continue
            if modern:
                covered.add(sid)
            parent, cwd = info.get(sid, (None, None))
            run = book.run("opencode", sid, child=bool(parent), project=cwd)
            t = obj(data.get("time")).get("created") or created
            if role == "user":
                book.add(run, t, turns=1)
                continue
            u = obj(data.get("tokens"))
            cache = obj(u.get("cache"))
            read = number(cache.get("read"))
            tokens = Usage.from_counts(
                number(u.get("input")) + read + number(cache.get("write")),
                number(u.get("output")) + number(u.get("reasoning")),
                read,
                u.get("total"),
            )
            calls = [
                p.get("name") or p.get("tool")
                for p in array(data.get("content"))
                if obj(p).get("type") == "tool"
            ]
            model = obj(data.get("model")).get("id") or data.get("modelID")
            book.add(run, t, model=model, usage=tokens, tools=calls or tools.get(mid, ()))


def opencode(path, book):
    if not path.is_file() or path.is_symlink():
        return
    try:
        with closing(
            sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True, timeout=2)
        ) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            tables = _tables(db)
            if not tables.intersection(("session_message", "message")):
                book.problems["Incompatible OpenCode databases"] += 1
                return
            _messages(db, book, tables)
            book.files["opencode"] += 1
    except sqlite3.Error:
        book.problems["Unreadable OpenCode databases"] += 1
