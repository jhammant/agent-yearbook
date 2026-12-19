"""All fixtures are invented. Tests never read the developer's home directory."""

import gzip
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from yearbook import streams
from yearbook.agents import Seen, scan_agent
from yearbook.book import Book, Usage, api_usage
from yearbook.imports import chats, events, gemini, lmstudio
from yearbook.opencode import opencode

WHEN = "2026-05-01T21:26:00Z"
MS = 1777670760000
CANARY = "PRIVATE_ONLY_59c2_</script><script>alert(1)</script>"


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.book = Book(2026, "UTC")

    def write(self, name, records):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".json"):
            path.write_text(json.dumps(records), encoding="utf8")
        else:
            data = b"".join(json.dumps(r).encode() + b"\n" for r in records)
            if name.endswith(".gz"):
                data = gzip.compress(data)
            if name.endswith(".zst"):
                data = streams.zstd.compress(data)
            path.write_bytes(data)
        return path

    def total(self):
        report = self.book.report()
        self.assertNotIn("PRIVATE_ONLY", json.dumps(report))
        self.assertEqual(report, self.book.report())
        return report["total"]


class UsageTests(Fixture):
    def test_input_and_output_accounting_by_provider(self):
        anthropic = api_usage(
            {
                "input_tokens": 10,
                "cache_creation_input_tokens": 40,
                "cache_read_input_tokens": 100,
                "output_tokens": 7,
            }
        )
        openai = api_usage(
            {
                "input_tokens": 150,
                "input_tokens_details": {"cached_tokens": 100},
                "output_tokens": 7,
                "output_tokens_details": {"reasoning_tokens": 5},
                "total_tokens": 157,
            }
        )
        self.assertEqual(anthropic, Usage(150, 7, 100))
        self.assertEqual(openai, anthropic)

    def test_cumulative_reset_and_repeats(self):
        self.assertEqual(Usage(100, 4).delta(Usage(100, 4)), Usage())
        self.assertEqual(Usage(12, 2).delta(Usage(100, 4)), Usage(12, 2))
        self.assertEqual(Usage(112, 7).delta(Usage(100, 4)), Usage(12, 3))

    def test_filter_in_chosen_zone_and_include_only_in_year_usage(self):
        b = Book(2026, "America/New_York")
        run = b.run("codex", 1)
        b.add(run, "2026-01-01T01:30:00Z", usage=Usage(100))
        b.add(run, "2027-01-01T01:30:00Z", usage=Usage(10))
        t = b.report()["total"]
        self.assertEqual(t["tokens"], 10)
        self.assertEqual(t["hours"][20], 1)
        self.assertEqual(t["days"], {"2026-12-31": 1})

    def test_untrusted_metadata_and_malformed_counts(self):
        run = self.book.run("local", CANARY, project=CANARY)
        u = api_usage({"input_tokens": -1, "output_tokens": True, "total_tokens": 20})
        self.book.add(run, "bad time", turns=3)
        self.book.add(run, WHEN, turns=-3, tools=[CANARY], model=CANARY, usage=u)
        t = self.total()
        self.assertEqual((t["input"], t["output"], t["tokens"], t["turns"]), (0, 0, 20, 0))
        self.assertEqual(t["models"], {"Other models": 20})
        self.assertEqual(self.book.problems["Missing or invalid timestamps"], 1)

    def test_session_and_subagent_are_separate_across_resumes(self):
        parent = self.book.run("kimi", 42)
        self.book.add(parent, "2026-09-01T10:00:00Z")
        self.book.add(self.book.run("kimi", 42), WHEN, turns=1)
        self.book.add(self.book.run("kimi", 42, child=True), WHEN, usage=Usage(10))
        t = self.total()
        self.assertEqual((t["sessions"], t["agents"], t["metered"]), (1, 1, 1))
        self.assertEqual(t["months"][4], 1)
        self.assertEqual(len(t["days"]), 2)


class AgentTests(Fixture):
    def test_claude_split_responses_gzip_backup_and_subagent(self):
        base = {"timestamp": WHEN, "sessionId": "same", "cwd": CANARY}
        turn = {**base, "uuid": "u", "type": "user", "message": {"content": CANARY}}
        answer = {
            **base,
            "uuid": "a",
            "type": "assistant",
            "message": {
                "id": "msg1",
                "model": "claude-sonnet",
                "usage": {"input_tokens": 17, "output_tokens": 9, "cache_read_input_tokens": 100},
                "content": [{"type": "tool_use", "name": "Read", "id": "t"}],
            },
        }
        split = {
            **answer,
            "uuid": "b",
            "message": {
                **answer["message"],
                "content": [{"type": "tool_use", "name": "Edit", "id": "w"}],
            },
        }
        result = {**base, "type": "user", "message": {"content": [{"type": "tool_result"}]}}
        self.write("proj/a.jsonl", [turn, answer, split, result])
        self.write("proj/copy.jsonl.gz", [turn, answer, split, result])
        self.write("proj/a/subagents/agent-1.jsonl", [{**turn, "agentId": "one", "uuid": "child"}])
        scan_agent(self.book, "claude", [self.root])
        t = self.total()
        self.assertEqual((t["sessions"], t["agents"], t["tokens"]), (1, 1, 126))
        self.assertEqual((t["tools"], t["turns"]), (2, 2))
        self.assertEqual(t["projects"], 1)
        self.assertEqual(self.book.files["claude"], 3)

    def test_claude_counts_largest_streamed_usage_in_either_order(self):
        def chunk(rid, count):
            return {
                "timestamp": WHEN,
                "sessionId": "s",
                "type": "assistant",
                "message": {
                    "id": rid,
                    "model": "claude",
                    "usage": {
                        "input_tokens": 5,
                        "output_tokens": count,
                        "cache_read_input_tokens": 20,
                    },
                },
            }

        self.write("s.jsonl", [chunk("a", 2), chunk("a", 70), chunk("b", 70), chunk("b", 2)])
        scan_agent(self.book, "claude", [self.root])

        total = self.total()
        self.assertEqual((total["tokens"], total["output"], total["cached"]), (190, 140, 40))
        self.assertEqual(total["metered"], 1)

    def test_history_recovers_expired_and_resumed_dates_without_recounting(self):
        history = self.write(
            "history.jsonl",
            [
                {"sessionId": "existing", "timestamp": WHEN, "display": CANARY},
                {"sessionId": "existing", "timestamp": "2026-05-02", "display": CANARY},
                {"sessionId": "gone", "timestamp": "2026-05-03", "display": CANARY},
                {"sessionId": "gone", "timestamp": "2026-05-03", "display": CANARY},
                {"sessionId": "cmd", "timestamp": "2026-05-04", "display": "/usage"},
                {"sessionId": "blank", "timestamp": "2026-05-05", "display": "  "},
                {"sessionId": "past", "timestamp": "2025-05-06", "display": CANARY},
            ],
        )
        stats = self.write(
            "stats-cache.json",
            {
                "dailyActivity": [
                    {"date": "2026-05-01", "messageCount": 900},
                    {"date": "2026-05-06", "messageCount": 4},
                    {"date": "2026-05-07", "messageCount": 0},
                    {"date": "2025-05-06", "messageCount": 1},
                ]
            },
        )
        log = self.write(
            "s.jsonl",
            [
                {
                    "timestamp": WHEN,
                    "type": "user",
                    "sessionId": "existing",
                    "message": {"content": CANARY},
                }
            ],
        )
        scan_agent(self.book, "claude", [stats, history, log])

        t = self.total()
        self.assertEqual(t["days"], {f"2026-05-0{d}": 1 for d in (1, 2, 3, 6)})
        self.assertEqual((t["sessions"], t["turns"], t["tokens"], sum(t["hours"])), (2, 2, 0, 2))

    def test_codex_history_date_uses_local_zone(self):
        self.book = Book(2026, "Europe/London")
        history = self.write(
            "history.jsonl", [{"ts": "2026-05-01T23:30:00Z", "session_id": CANARY, "text": CANARY}]
        )
        scan_agent(self.book, "codex", [history])

        self.assertEqual(self.total()["days"], {"2026-05-02": 1})

    def test_optional_claude_history_index_recovers_only_missing_mains(self):
        path = self.root / "history.db"
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE sessions (sid,id,source,is_subagent)")
            db.execute("CREATE TABLE messages (session_sid,ts,role)")
            db.executemany(
                "INSERT INTO sessions VALUES (?,?,?,?)",
                [
                    (1, CANARY, "claude", 0),
                    (2, "agent-id", "claude", 0),
                    (3, "x", "claude", 1),
                    (4, "c", "codex", 0),
                ],
            )
            db.executemany(
                "INSERT INTO messages VALUES (?,?,?)", [(i, WHEN, "user") for i in range(1, 5)]
            )
        history = self.write(
            "history.jsonl", [{"sessionId": CANARY, "timestamp": WHEN, "display": CANARY}]
        )
        scan_agent(self.book, "claude", [path, history])
        t = self.total()
        self.assertEqual((t["sessions"], t["agents"], t["turns"]), (1, 0, 1))

    def test_cowork_reads_only_transcript_and_skips_audit_copy(self):
        record = {
            "timestamp": WHEN,
            "sessionId": "s",
            "type": "user",
            "message": {"content": CANARY},
        }
        self.write("agent/.claude/projects/p/12345678-1111-2222-3333-444444444444.jsonl", [record])
        self.write("agent/audit.jsonl", [record])
        self.write("agent/.other/12345678-1111-2222-3333-444444444444.jsonl", [record])
        scan_agent(self.book, "cowork", [self.root])

        t = self.total()
        self.assertEqual((t["sessions"], t["turns"], t["coding"]), (1, 1, 0))

    def test_pi_and_aider_skip_empty_sessions(self):
        self.write(
            "pi/p.jsonl",
            [
                {
                    "timestamp": WHEN,
                    "type": "message",
                    "message": {
                        "role": "assistant",
                        "usage": {"input": 10, "output": 1, "cacheRead": 20},
                    },
                }
            ],
        )
        path = self.root / ".aider.chat.history.md"
        path.write_text(
            "# aider chat started at 2026-02-03 14:20:00\n> setup\n# aider chat started at 2026-02-04 07:00:00\n#### "
            + CANARY
        )
        scan_agent(self.book, "aider", [path])
        scan_agent(self.book, "pi", [self.root / "pi"])
        t = self.total()
        self.assertEqual((t["sessions"], t["tokens"], t["cached"]), (2, 31, 20))
        self.assertNotIn("2026-02-03", t["days"])

    def test_codex_response_ids_beat_duplicate_cumulative_snapshots(self):
        meta = {"type": "session_meta", "payload": {"id": "root", "cwd": CANARY}}
        event = {"type": "event_msg", "timestamp": WHEN, "payload": {"type": "task_started"}}
        token = {
            "type": "token_usage_record",
            "timestamp": WHEN,
            "payload": {
                "response_id": "r1",
                "usage": {"input_tokens": 75, "output_tokens": 25, "cached_input_tokens": 60},
                "model": "gpt-5",
            },
        }
        snapshot = {
            "type": "event_msg",
            "timestamp": WHEN,
            "payload": {
                "type": "token_count",
                "info": {"total_token_usage": {"input_tokens": 999}},
            },
        }
        call = {
            "type": "response_item",
            "timestamp": WHEN,
            "payload": {"type": "function_call", "call_id": "call", "name": "exec_command"},
        }
        self.write("a.jsonl", [meta, event, token, token, snapshot, call, call])
        self.write("copy.jsonl", [meta, event, token])
        self.write(
            "sub.jsonl",
            [
                {
                    "type": "session_meta",
                    "payload": {"id": "child", "source": {"subagent": {"thread_spawn": {}}}},
                },
                event,
            ],
        )
        scan_agent(self.book, "codex", [self.root])
        t = self.total()
        self.assertEqual((t["tokens"], t["cached"], t["tools"]), (100, 60, 1))
        self.assertEqual((t["sessions"], t["agents"], t["turns"]), (1, 1, 2))

    def test_codex_older_cumulative_stream_crosses_year_boundary(self):
        def usage(ts, n):
            return {
                "type": "event_msg",
                "timestamp": ts,
                "payload": {
                    "type": "token_count",
                    "info": {"total_token_usage": {"input_tokens": n, "total_tokens": n}},
                },
            }

        self.write(
            "r.jsonl",
            [usage("2025-12-31T23:59:00Z", 40), usage(WHEN, 60), usage(WHEN, 60), usage(WHEN, 4)],
        )
        scan_agent(self.book, "codex", [self.root])
        self.assertEqual(self.total()["tokens"], 24)

    @unittest.skipIf(streams.zstd is None, "stdlib Zstandard unavailable")
    def test_codex_zst_and_non_metric_compaction(self):
        message = {"type": "event_msg", "timestamp": WHEN, "payload": {"type": "user_message"}}
        path = self.write("r.jsonl.zst", [message])
        large = b'{"type":"compacted","payload":"' + b"x" * 800 + b'"}\n'
        path.write_bytes(streams.zstd.compress(large) + path.read_bytes())
        with patch.object(streams, "LINE_LIMIT", 256):
            scan_agent(self.book, "codex", [self.root])
        self.assertEqual(self.total()["turns"], 1)
        self.assertFalse(self.book.problems)

    def test_skips_broken_lines_and_symlinks(self):
        p = self.write(
            "a.jsonl",
            [{"type": "event_msg", "timestamp": WHEN, "payload": {"type": "task_started"}}],
        )
        with p.open("ab") as f:
            f.write(b'"unfinished\n' + b"x" * 450 + b"\n")
        (self.root / "alias.jsonl").symlink_to(p)
        with patch.object(streams, "LINE_LIMIT", 256):
            scan_agent(self.book, "codex", [self.root])
        self.assertEqual(self.total()["sessions"], 1)
        self.assertEqual(self.book.files["codex"], 1)
        self.assertEqual(self.book.problems, {"Oversized records": 1, "Malformed records": 1})

    def test_kimi_wire_step_usage_fallback_and_prompt(self):
        u = {"inputOther": 20, "output": 9, "inputCacheRead": 50, "inputCacheCreation": 10}
        step = {
            "time": MS,
            "type": "context.append_loop_event",
            "event": {"type": "step.end", "usage": u},
        }
        data = [
            {"time": MS, "type": "turn.prompt", "input": CANARY},
            step,
            {"time": MS, "type": "usage.record", "usage": u, "model": "kimi"},
            {
                "time": MS,
                "type": "context.append_loop_event",
                "event": {"type": "tool.call", "name": "Shell"},
            },
        ]
        self.write("wd/session/agents/main/wire.jsonl", data)
        self.write("wd/session/agents/worker/wire.jsonl", [step])
        scan_agent(self.book, "kimi", [self.root])
        t = self.total()
        self.assertEqual((t["sessions"], t["agents"], t["tools"], t["turns"]), (1, 1, 1, 1))
        self.assertEqual((t["tokens"], t["cached"]), (178, 100))

    def test_kimi_classic_status_update(self):
        self.write(
            "old/wire.jsonl",
            [
                {"timestamp": WHEN, "message": {"type": "TurnBegin"}},
                {
                    "timestamp": WHEN,
                    "message": {
                        "type": "StatusUpdate",
                        "payload": {
                            "token_usage": {"input_other": 5, "output": 10, "input_cache_read": 50}
                        },
                    },
                },
            ],
        )
        scan_agent(self.book, "kimi", [self.root])
        self.assertEqual(self.total()["tokens"], 65)

    def test_copilot_and_openclaw(self):
        self.write(
            "a/events.jsonl",
            [
                {"type": "user.message", "timestamp": WHEN},
                {
                    "type": "assistant.usage",
                    "timestamp": WHEN,
                    "data": {"inputTokens": 15, "outputTokens": 5},
                },
            ],
        )
        self.write(
            "b/sessions/id.jsonl",
            [
                {
                    "type": "message",
                    "timestamp": WHEN,
                    "message": {
                        "role": "assistant",
                        "usage": {"input": 20, "output": 3, "cacheRead": 50},
                        "content": [{"type": "toolCall", "name": "web"}],
                    },
                }
            ],
        )
        scan_agent(self.book, "copilot", [self.root / "a"])
        scan_agent(self.book, "openclaw", [self.root / "b"])
        t = self.total()
        self.assertEqual((t["sessions"], t["tokens"], t["tools"]), (2, 93, 1))

    def test_gemini_and_lmstudio_selected_generations(self):
        g = self.write(
            "gem.json",
            {
                "startTime": WHEN,
                "messages": [
                    {"type": "user"},
                    {
                        "type": "gemini",
                        "tokens": {
                            "input": 100,
                            "output": 5,
                            "thoughts": 4,
                            "cached": 10,
                            "total": 109,
                        },
                    },
                ],
            },
        )
        variant = {
            "role": "assistant",
            "steps": [
                {
                    "genInfo": {
                        "identifier": "local-qwen",
                        "stats": {
                            "promptTokensCount": 51,
                            "predictedTokensCount": 7,
                            "totalTokensCount": 58,
                        },
                    }
                }
            ],
        }
        local = self.write(
            "local.json",
            {
                "createdAt": MS,
                "tokenCount": 10000,
                "messages": [
                    {"versions": [{"role": "user", "content": CANARY}]},
                    {"versions": [variant, variant], "currentlySelected": 1},
                ],
            },
        )
        lmstudio(local, self.book, Seen())
        gemini(g, self.book, Seen())
        t = self.total()
        self.assertEqual((t["sessions"], t["coding"], t["turns"]), (2, 1, 2))
        self.assertEqual(t["tokens"], 167)


class ImportTests(Fixture):
    def test_chatgpt_branch_and_claude_export_zip(self):
        def node(role, node_id, parent=None):
            return {
                "parent": parent,
                "message": {
                    "id": node_id,
                    "author": {"role": role},
                    "create_time": MS / 1000,
                    "content": CANARY,
                },
            }

        gpt = {
            "title": CANARY,
            "id": "cid",
            "current_node": "b",
            "mapping": {
                "a": node("user", "a"),
                "b": node("assistant", "b", "a"),
                "c": node("user", "c", "a"),
            },
        }
        claude = {
            "uuid": "c",
            "name": CANARY,
            "chat_messages": [
                {"sender": "human", "created_at": WHEN, "text": CANARY},
                {"sender": "assistant", "created_at": WHEN, "usage": {"output_tokens": 9}},
            ],
        }
        path = self.root / "export.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("data/conversations-000.json", json.dumps([gpt]))
            z.writestr("data/conversations-001.json", json.dumps([gpt]))
            z.writestr("../should-not-exist.txt", CANARY)
        seen = Seen()
        chats(path, self.book, seen)
        chats(self.write("conversations.json", [claude]), self.book, seen)
        t = self.total()
        self.assertEqual(
            (t["sessions"], t["coding"], t["turns"], t["tokens"], t["metered"]), (2, 0, 2, 9, 1)
        )
        self.assertFalse((self.root.parent / "should-not-exist.txt").exists())

    def test_oversized_zip_rejected_before_reading(self):
        path = self.root / "export.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("conversations.json", "[]" * 30)
        with patch("yearbook.imports.DOC_LIMIT", 5), self.assertRaises(ValueError):
            chats(path, self.book, Seen())

    def test_custom_events_dedup_and_ollama_final_only(self):
        item = {
            "source": CANARY,
            "model": CANARY,
            "timestamp": WHEN,
            "session_id": CANARY,
            "event_id": "a",
            "kind": "coding",
            "tools": ["Bash", "Edit"],
            "input_tokens": 7,
            "output_tokens": 4,
        }
        path = self.write(
            "events.jsonl",
            [
                item,
                item,
                {"done": False, "created_at": WHEN, "response": CANARY},
                {
                    "done": True,
                    "created_at": WHEN,
                    "eval_count": 3,
                    "prompt_eval_count": 24,
                    "model": "llama3",
                },
                {"prompt": CANARY},
            ],
        )
        events(path, self.book, Seen())
        t = self.total()
        self.assertEqual((t["sessions"], t["coding"], t["tools"], t["tokens"]), (2, 1, 2, 38))
        self.assertEqual(self.book.problems["Events missing an ID or timestamp"], 1)

    def test_opencode_old_and_new_tables_overlap_without_double_counting(self):
        path = self.root / "opencode.db"
        db = sqlite3.connect(path)
        db.executescript("""
            CREATE TABLE session (id, parent_id, directory);
            CREATE TABLE session_v2 (id, parent_id, directory);
            CREATE TABLE message (id,session_id,time_created,data);
            CREATE TABLE session_message (id,session_id,time_created,type,data);
            CREATE TABLE part (message_id,data);
        """)
        db.execute("insert into session_v2 values ('x',NULL,?)", (CANARY,))
        db.execute("insert into session values ('y','x',?)", (CANARY,))
        msg = json.dumps(
            {
                "role": "assistant",
                "tokens": {
                    "input": 7,
                    "output": 5,
                    "cache": {"read": 12, "write": 4},
                    "reasoning": 2,
                },
                "content": [{"type": "tool", "name": "read"}],
            }
        )
        db.execute("insert into session_message values ('id','x',?,'assistant',?)", (MS, msg))
        db.execute("insert into message values ('id','x',?,?)", (MS, msg))
        db.execute("insert into message values ('id2','y',?,?)", (MS, msg))
        db.commit()
        db.close()
        before = path.read_bytes()
        opencode(path, self.book)
        t = self.total()
        self.assertEqual((t["sessions"], t["agents"], t["tokens"], t["tools"]), (1, 1, 60, 2))
        self.assertEqual(before, path.read_bytes())


class MoreFormats(Fixture):
    def test_open_webui_selected_branch_uses_ollama_info(self):
        graph = {
            "prompt": {"role": "user", "timestamp": MS, "content": CANARY},
            "unused": {"role": "assistant", "timestamp": MS, "info": {"eval_count": 999}},
            "answer": {
                "role": "assistant",
                "timestamp": MS,
                "parentId": "prompt",
                "model": "qwen-coder",
                "info": {"prompt_eval_count": 71, "eval_count": 19, "duration": 12345},
            },
        }
        path = self.write(
            "webui.json",
            [{"id": "chat", "chat": {"history": {"currentId": "answer", "messages": graph}}}],
        )
        chats(path, self.book, Seen())
        t = self.total()
        self.assertEqual((t["tokens"], t["sessions"], t["coding"], t["turns"]), (90, 1, 0, 1))
        self.assertEqual(t["models"], {"Qwen": 90})

    def test_native_openai_and_anthropic_api_responses(self):
        path = self.write(
            "api.jsonl",
            [
                {
                    "object": "chat.completion",
                    "id": "a",
                    "created": MS,
                    "choices": [{"message": {"tool_calls": [{"function": {"name": "read"}}]}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 14},
                },
                {
                    "object": "response",
                    "id": "b",
                    "created_at": MS,
                    "output": [{"type": "function_call", "name": "shell"}],
                    "usage": {"input_tokens": 31, "output_tokens": 17},
                },
                {
                    "type": "message",
                    "role": "assistant",
                    "id": "c",
                    "timestamp": WHEN,
                    "content": [{"type": "tool_use", "name": "Edit"}],
                    "usage": {
                        "cache_read_input_tokens": 31,
                        "input_tokens": 12,
                        "output_tokens": 3,
                    },
                },
            ],
        )
        events(path, self.book, Seen())
        t = self.total()
        self.assertEqual((t["sessions"], t["tokens"], t["cached"], t["tools"]), (3, 120, 31, 3))
        self.assertEqual(
            {s["name"] for s in self.book.report()["sources"]}, {"Anthropic API", "OpenAI API"}
        )

    def test_local_time_mixed_epoch_and_iso(self):
        b = Book(2026)
        run = b.run("other", 1)
        b.add(run, "2026-05-01T12:00:00Z", turns=1)
        b.add(run, MS, turns=1)
        self.assertEqual(b.report()["total"]["turns"], 2)
