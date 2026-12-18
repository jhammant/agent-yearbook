"""Import chats, local inference and custom usage without keeping message content."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

from .book import SOURCES, Usage, api_usage, array, number, obj
from .streams import DOC_LIMIT, document, rows, walk


def lmstudio(path, book, seen):
    data = obj(document(path))
    sid = data.get("id") or (data.get("createdAt"), path.stem)
    if seen.duplicate("session", sid):
        return
    run = book.run("lmstudio", sid)
    for m in array(data.get("messages")):
        versions = array(obj(m).get("versions"))
        index = number(obj(m).get("currentlySelected"))
        if index >= len(versions):
            continue
        v = obj(versions[index])
        stamp = v.get("createdAt") or data.get("createdAt")
        if v.get("role") == "user":
            book.add(run, stamp, turns=1)
        elif v.get("role") == "assistant":
            for step in array(v.get("steps")):
                info = obj(obj(step).get("genInfo"))
                stats = obj(info.get("stats"))
                if stats:
                    u = Usage.from_counts(
                        stats.get("promptTokensCount"),
                        stats.get("predictedTokensCount"),
                        total=stats.get("totalTokensCount"),
                    )
                    book.add(
                        run,
                        stamp,
                        model=info.get("identifier") or info.get("indexedModelIdentifier"),
                        usage=u,
                    )


def gemini(path, book, seen):
    data = obj(document(path))
    sid = data.get("sessionId") or path.stem
    if seen.duplicate("session", sid):
        return
    run = book.run("gemini", sid, project=data.get("projectHash"))
    for msg in array(data.get("messages")):
        m = obj(msg)
        t = m.get("timestamp") or data.get("startTime")
        if m.get("type") == "user":
            book.add(run, t, turns=1)
        elif m.get("type") == "gemini":
            u = obj(m.get("tokens"))
            usage = Usage.from_counts(
                u.get("input"),
                number(u.get("output")) + number(u.get("thoughts")),
                u.get("cached"),
                u.get("total"),
            )
            book.add(
                run,
                t,
                model=m.get("model") or "gemini",
                usage=usage,
                tools=[obj(call).get("name") for call in array(m.get("toolCalls"))],
            )


def _branch(nodes, current, parent_key):
    # Follow the displayed branch after regenerations. Break corrupt cycles.
    if not isinstance(current, str) or current not in nodes:
        yield from nodes.values()
        return
    visited = set()
    while isinstance(current, str) and current in nodes and current not in visited:
        visited.add(current)
        node = obj(nodes[current])
        yield node
        current = node.get(parent_key)


def _conversations(data, book, seen):
    if isinstance(data, dict):
        data = data.get("conversations", [data])
    if not isinstance(data, list):
        raise ValueError("Expected conversations")
    recognized = set()
    for chat in data:
        if not isinstance(chat, dict):
            continue
        if "mapping" in chat:
            source = "chatgpt"
            nodes = _branch(obj(chat.get("mapping")), chat.get("current_node"), "parent")
            stream = (obj(obj(n).get("message")) for n in nodes)
        elif "history" in obj(chat.get("chat")):
            source = "openwebui"
            history = obj(chat["chat"].get("history"))
            stream = _branch(obj(history.get("messages")), history.get("currentId"), "parentId")
        elif "chat_messages" in chat:
            source = "claude-chat"
            stream = (obj(m) for m in array(chat["chat_messages"]))
        else:
            continue
        recognized.add(source)
        sid = chat.get("conversation_id") or chat.get("uuid") or chat.get("id")
        if not sid:
            sid = hashlib.blake2s(json.dumps(chat, sort_keys=True).encode()).hexdigest()
        run = book.run(source, sid)
        for index, m in enumerate(stream):
            m = obj(m)
            role = m.get("sender") or obj(m.get("author")).get("role") or m.get("role")
            meta = obj(m.get("metadata"))
            if role not in ("user", "assistant", "human") or meta.get(
                "is_visually_hidden_from_conversation"
            ):
                continue
            mid = m.get("uuid") or m.get("id") or index
            if seen.duplicate(source, (sid, mid)):
                continue
            stamp = (
                m.get("timestamp")
                or m.get("create_time")
                or m.get("created_at")
                or chat.get("create_time")
                or chat.get("created_at")
            )
            usage = Usage()
            if role == "assistant":
                info = obj(m.get("info"))
                usage = api_usage(m.get("usage") or meta.get("usage") or info)
                if not usage.total:
                    usage = Usage.from_counts(info.get("prompt_eval_count"), info.get("eval_count"))
            book.add(
                run,
                stamp,
                turns=int(role != "assistant"),
                model=meta.get("model_slug") or m.get("model"),
                usage=usage,
            )
    for source in recognized:
        book.files[source] += 1
    if data and not recognized:
        book.problems["Unrecognized conversation exports"] += 1


def _is_conversation_file(name):
    return bool(re.fullmatch(r"conversations(?:[-_]\d+)?\.json", Path(name).name, re.I))


def chats(path, book, seen):
    if path.is_dir():
        found = False
        for f in walk(path, book):
            if _is_conversation_file(f.name):
                _conversations(document(f), book, seen)
                found = True
        if not found:
            raise ValueError("No conversations found")
    elif path.suffix.lower() == ".zip":
        # Never extract an archive to disk, even if it contains path traversal entries.
        with zipfile.ZipFile(path) as archive:
            entries = [f for f in archive.infolist() if _is_conversation_file(f.filename)]
            if not entries or sum(f.file_size for f in entries) > DOC_LIMIT or len(entries) > 1000:
                raise ValueError("Missing or oversized conversation files")
            for entry in entries:
                if entry.flag_bits & 1 or entry.compress_type not in (
                    zipfile.ZIP_STORED,
                    zipfile.ZIP_DEFLATED,
                ):
                    raise ValueError("Unsupported ZIP entry")
                with archive.open(entry) as f:
                    _conversations(json.load(f), book, seen)
    else:
        _conversations(document(path), book, seen)


def _event(r, book, seen):
    ollama = "eval_count" in r or "prompt_eval_count" in r
    if ollama and r.get("done") is False:
        return
    if "done" in r and not ollama and not r.get("done"):
        return
    kind = r.get("object")
    inferred = "openai" if kind in ("chat.completion", "response", "text_completion") else "other"
    if r.get("type") == "message" and r.get("role") == "assistant" and "usage" in r:
        inferred = "anthropic"
    source = r.get("source") or ("ollama" if ollama else inferred)
    if not isinstance(source, str) or source not in SOURCES:
        source = "other"
    stamp = r.get("timestamp") or r.get("created_at") or r.get("created")
    ident = r.get("session_id") or r.get("conversation_id") or r.get("id")
    if not ident and ollama:
        ident = stamp  # A final Ollama response without a session ID represents one request.
    if not isinstance(ident, (str, int)) or not ident or not book.moment(stamp):
        book.problems["Events missing an ID or timestamp"] += 1
        return
    event_id = r.get("event_id") or r.get("id") or (stamp if ollama else None)
    if seen.duplicate(source, (ident, event_id) if event_id else None):
        return
    kind = r.get("kind")
    run = book.run(
        source,
        ident,
        child=kind == "agent",
        coding=kind == "coding" if kind in ("coding", "chat") else None,
        project=r.get("project"),
    )
    if ollama:
        usage = Usage.from_counts(r.get("prompt_eval_count"), r.get("eval_count"))
    else:
        usage = api_usage(r.get("usage") or r)
    calls = array(r.get("tools")) or array(obj(r.get("message")).get("tool_calls"))
    if not calls:
        for choice in array(r.get("choices")):
            calls.extend(array(obj(obj(choice).get("message")).get("tool_calls")))
        calls.extend(c for c in array(r.get("output")) if obj(c).get("type") == "function_call")
        calls.extend(c for c in array(r.get("content")) if obj(c).get("type") == "tool_use")
    book.add(
        run,
        stamp,
        turns=number(r.get("turns", 1)),
        usage=usage,
        model=r.get("model"),
        tools=[
            obj(call.get("function")).get("name") or call.get("name")
            if isinstance(call, dict)
            else call
            for call in calls
        ],
    )


def events(path, book, seen):
    if path.suffix.lower() == ".json":
        data = document(path)
        stream = data if isinstance(data, list) else [data]
    else:
        stream = rows(path, book)
    for item in stream:
        _event(obj(item), book, seen)
