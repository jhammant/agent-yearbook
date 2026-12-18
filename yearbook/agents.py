"""Readers for transcript-based coding agents."""

from __future__ import annotations

from pathlib import Path

from .book import Book, Usage, api_usage, array, number, obj
from .streams import read_file, rows, walk

JSONL = (".jsonl", ".jsonl.zst", ".jsonl.gz")


class Seen:
    """Deduplicate provider IDs without keeping transcript strings in memory."""

    def __init__(self):
        self.keys = set()

    def duplicate(self, kind, ident):
        if not ident:
            return False
        key = hash((kind, str(ident)))
        if key in self.keys:
            return True
        self.keys.add(key)
        return False


def claude(path: Path, book: Book, seen: Seen):
    stem = path.name.split(".jsonl")[0]
    sub = stem.startswith("agent-") or "subagents" in path.parts

    # Current logs also contain large request payloads which mirror the transcript.
    def relevant(line):
        return not line.startswith(
            (
                b'{"type":"api-request',
                b'{"type":"data-flow-records"',
                b'{"type":"attachment"',
                b'{"type":"last-prompt"',
            )
        )

    for r in rows(path, book, keep=relevant):
        kind = r.get("type")
        if kind not in ("assistant", "user"):
            continue
        msg = obj(r.get("message"))
        if not msg or r.get("isMeta") or msg.get("model") == "<synthetic>":
            continue
        content = msg.get("content")
        if kind == "user":
            if r.get("isCompactSummary") or r.get("toolUseResult") is not None:
                continue
            if isinstance(content, list) and not any(obj(b).get("type") == "text" for b in content):
                continue
        if seen.duplicate("row", r.get("uuid")):
            continue
        child = sub or bool(r.get("isSidechain") or r.get("agentId"))
        sid = r.get("sessionId") or stem
        if child:
            sid = (sid, r.get("agentId") or stem)
        run = book.run("claude", sid, child=child, project=r.get("cwd"))
        if kind == "user":
            book.add(run, r.get("timestamp"), turns=1)
            continue
        # One API request can emit many assistant blocks with identical usage.
        tools = [
            b.get("name")
            for b in array(content)
            if obj(b).get("type") in ("tool_use", "server_tool_use")
            and not seen.duplicate("tool", b.get("id"))
        ]
        response = msg.get("id") or r.get("requestId")
        if seen.duplicate("response", response):
            if tools:
                book.add(run, r.get("timestamp"), tools=tools)
        else:
            book.add(
                run,
                r.get("timestamp"),
                tools=tools,
                model=msg.get("model"),
                usage=api_usage(msg.get("usage")),
            )


def _codex_line(line):
    # Skip large tool results before parsing. Do not search inside prompt text.
    head = line[:500]
    return not any(
        t in head
        for t in (
            b'"type":"function_call_output"',
            b'"type":"custom_tool_call_output"',
            b'"type":"world_state"',
            b'"type":"compacted"',
            b'"type":"additional_tools"',
            b'"type":"item_completed"',
            b'"type":"reasoning"',
        )
    )


def codex(path: Path, book: Book, seen: Seen):
    run = None
    model = None
    previous = Usage()
    cumulative = []
    responses = []
    starts = []
    prompts = []
    messages = []
    for r in rows(path, book, keep=_codex_line):
        k, p, t = r.get("type"), obj(r.get("payload")), r.get("timestamp")
        what = p.get("type")
        if k == "session_meta":
            if run is not None:
                continue
            source = p.get("source")
            child = (
                bool(p.get("parent_thread_id") or p.get("agent_path") or p.get("agent_nickname"))
                or "subagent" in obj(source)
                or source == "subagent"
                or p.get("thread_source") == "subagent"
            )
            sid = p.get("id") or p.get("session_id") or path.name.split(".jsonl")[0]
            if seen.duplicate("session", sid):
                return
            run = book.run("codex", sid, child=child, project=p.get("cwd"))
            model = p.get("model")
            continue
        if run is None:
            run = book.run("codex", path.name.split(".jsonl")[0])
        if k == "turn_context":
            model = p.get("model") or model
            if run.project is None and p.get("cwd"):
                run.project = hash(str(p["cwd"]))
        elif k == "event_msg":
            if what == "task_started":
                starts.append(t)
            elif what == "user_message":
                prompts.append(t)
            elif what == "token_count":
                info = obj(p.get("info"))
                if info.get("total_token_usage"):
                    total = api_usage(info["total_token_usage"])
                    delta = total.delta(previous)
                    previous = total
                else:
                    delta = api_usage(info.get("last_token_usage"))
                if delta.total:
                    cumulative.append((t, delta, model))
        elif k == "token_usage_record":
            u = api_usage(p.get("usage"))
            if u.total:
                responses.append((t, u, p.get("model") or model, p.get("response_id")))
        elif k == "response_item":
            if what in ("function_call", "custom_tool_call", "web_search_call", "local_shell_call"):
                if not seen.duplicate("call", p.get("call_id") or p.get("id")):
                    book.add(run, t, tools=[p.get("name") or what])
            elif what == "message" and p.get("role") == "user":
                messages.append(t)
            elif what == "message" and p.get("role") == "assistant":
                book.add(run, t)
    for stamp in starts or prompts or messages:
        book.add(run, stamp, turns=1)
    # Newer versions write both event types. Repeated cumulative snapshots can
    # lag the final request. Prefer actual response records when available.
    if responses:
        for stamp, usage, label, rid in responses:
            if not seen.duplicate("response", rid):
                book.add(run, stamp, usage=usage, model=label)
    else:
        for stamp, usage, label in cumulative:
            book.add(run, stamp, usage=usage, model=label)


def kimi_usage(data):
    u = obj(data)
    read = number(u.get("inputCacheRead", u.get("input_cache_read")))
    created = number(u.get("inputCacheCreation", u.get("input_cache_creation")))
    uncached = number(u.get("inputOther", u.get("input_other")))
    return Usage.from_counts(uncached + created + read, u.get("output"), read)


def _kimi_line(line):
    return not line.startswith(
        (
            b'{"type":"llm.tools_snapshot"',
            b'{"type":"mcp.tools_discovered"',
            b'{"type":"tools.',
            b'{"type":"context.append_message"',
            b'{"type":"agent.message.appended"',
        )
    )


def kimi(path: Path, book: Book, seen: Seen):
    # Both session/<id>/wire.jsonl and session/<id>/agents/<agent>/wire.jsonl exist.
    nested = path.parent.parent.name == "agents"
    root = path.parents[2] if nested else path.parent
    agent = path.parent.name if nested else "main"
    if seen.duplicate("wire", (root.name, agent)):
        return
    run = book.run("kimi", (root.name, agent), child=agent != "main")
    model = "kimi"
    fallback = []
    recorded = False
    for r in rows(path, book, keep=_kimi_line):
        k = r.get("type")
        stamp = r.get("time") or r.get("timestamp")
        if k == "profile.bind":
            cwd = obj(r.get("environmentDisclosure")).get("cwd")
            if isinstance(cwd, str) and cwd:
                run.project = hash(cwd.rstrip("/\\"))
        elif k == "turn.prompt":
            book.add(run, stamp, turns=1)
        elif k == "llm.request":
            model = r.get("model") or model
        elif k == "usage.record":
            u = kimi_usage(r.get("usage"))
            if u.total:
                recorded = True
                book.add(run, stamp, usage=u, model=r.get("model") or model)
        elif k == "context.append_loop_event":
            ev = obj(r.get("event"))
            if ev.get("type") == "tool.call":
                book.add(run, stamp, tools=[ev.get("name")])
            elif ev.get("type") == "step.end":
                u = kimi_usage(ev.get("usage"))
                if u.total:
                    fallback.append((stamp, u, model))
        else:
            msg = obj(r.get("message")) or r
            payload = obj(msg.get("payload"))
            if msg.get("type") == "TurnBegin":
                book.add(run, stamp, turns=1)
            elif msg.get("type") == "ToolCall":
                book.add(run, stamp, tools=[obj(payload.get("function")).get("name")])
            elif msg.get("type") == "StatusUpdate":
                u = kimi_usage(payload.get("token_usage"))
                if u.total:
                    fallback.append((stamp, u, model))
    if not recorded:
        for stamp, u, label in fallback:
            book.add(run, stamp, usage=u, model=label)


def copilot(path, book, seen):
    sid = path.parent.name if path.name == "events.jsonl" else path.stem
    if seen.duplicate("session", sid):
        return
    run = book.run("copilot", sid)
    model = None
    for r in rows(path, book):
        k, t, data = r.get("type"), r.get("timestamp"), obj(r.get("data"))
        if k == "session.start":
            cwd = obj(data.get("context")).get("cwd")
            if isinstance(cwd, str) and cwd:
                run.project = hash(cwd)
        elif k == "user.message":
            book.add(run, t, turns=1)
        elif k == "tool.execution_start":
            book.add(run, t, tools=[data.get("toolName")])
        elif k == "assistant.message":
            book.add(run, t)
        elif k == "assistant.usage":
            model = data.get("model") or model
            book.add(
                run,
                t,
                usage=Usage.from_counts(
                    data.get("inputTokens"), data.get("outputTokens"), data.get("cacheReadTokens")
                ),
                model=model,
            )


def openclaw(path, book, seen):
    run = book.run("openclaw", path.name.split(".jsonl")[0])
    for r in rows(path, book):
        if r.get("type") != "message" or seen.duplicate("message", r.get("id")):
            continue
        m = obj(r.get("message"))
        t = r.get("timestamp") or m.get("timestamp")
        if m.get("role") == "user":
            book.add(run, t, turns=1)
        elif m.get("role") == "assistant":
            u = obj(m.get("usage"))
            read = number(u.get("cacheRead"))
            book.add(
                run,
                t,
                tools=[
                    b.get("name")
                    for b in array(m.get("content"))
                    if obj(b).get("type") == "toolCall"
                ],
                model=m.get("model"),
                usage=Usage.from_counts(
                    number(u.get("input")) + read + number(u.get("cacheWrite")),
                    u.get("output"),
                    read,
                    u.get("totalTokens"),
                ),
            )


READERS = {"claude": claude, "codex": codex, "kimi": kimi, "copilot": copilot, "openclaw": openclaw}


def scan_agent(book, source, roots, progress=None):
    seen = Seen()
    for root in roots:
        for path in walk(root, book):
            if not path.name.endswith(JSONL):
                continue
            if source == "kimi" and not path.name.startswith("wire.jsonl"):
                continue
            if source == "copilot" and path.name != "events.jsonl" and root != path:
                continue
            if source == "openclaw" and path.parent.name != "sessions" and root != path:
                continue
            if (
                source == "claude"
                and not path.name.startswith("agent-")
                and path.parent != root
                and len(path.relative_to(root).parts) > 2
            ):
                continue
            read_file(book, source, path, READERS[source], seen)
            if progress:
                progress(source, book.files[source])
