import base64
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from yearbook.book import Book, Usage
from yearbook.cli import main
from yearbook.demo import sample
from yearbook.gitstats import language, scan_git
from yearbook.merge import combine
from yearbook.render import render


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "story.html"
        self.data = self.root / "aggregate.json"
        env = patch.dict(
            os.environ,
            {
                "HOME": str(self.root),
                "USERPROFILE": str(self.root),
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "CLAUDE_CONFIG_DIR": str(self.root / ".claude"),
                "CODEX_HOME": str(self.root / ".codex"),
                "XDG_DATA_HOME": str(self.root / "data"),
            },
        )
        env.start()
        self.addCleanup(env.stop)

    def cli(self, *args):
        logs = io.StringIO()
        with contextlib.redirect_stdout(logs), contextlib.redirect_stderr(logs):
            status = main(
                [
                    "--year",
                    "2026",
                    "--tz",
                    "UTC",
                    "-o",
                    str(self.dest),
                    "--json",
                    str(self.data),
                    *map(str, args),
                ]
            )
        self.assertNotIn("canary", logs.getvalue())
        return status


class CLITests(Sandbox):
    def test_auto_discovery_to_private_offline_html(self):
        path = self.root / ".claude/projects/p/session.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text(
            json.dumps(
                {
                    "type": "assistant",
                    "timestamp": "2026-01-01T10:30:00Z",
                    "sessionId": "canary",
                    "message": {
                        "content": [{"type": "text", "text": "canary"}],
                        "usage": {"input_tokens": 9, "output_tokens": 3},
                    },
                }
            )
        )
        self.assertEqual(self.cli(), 0)
        summary = json.loads(self.data.read_bytes())
        self.assertEqual(summary["total"]["tokens"], 12)
        html = self.dest.read_text(encoding="utf-8")
        self.assertNotIn("canary", html + self.data.read_text())
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("$CSS", html)
        self.assertNotIn("$JS", html)
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(self.dest.stat().st_mode), 0o600)

    def test_demo_does_not_discover_or_read_history(self):
        with (
            patch("yearbook.cli.defaults", side_effect=AssertionError),
            patch("yearbook.cli.collect", side_effect=AssertionError),
        ):
            self.assertEqual(self.cli("--demo"), 0)
        self.assertTrue(json.loads(self.data.read_bytes())["demo"])

    def test_refuses_to_overwrite_without_force(self):
        self.dest.write_text("mine")
        with self.assertRaises(SystemExit):
            self.cli("--demo")
        self.assertEqual(self.dest.read_text(), "mine")
        self.assertEqual(self.cli("--force", "--demo"), 0)
        self.assertTrue(self.dest.read_text().startswith("<!doctype html>"))

    def test_rejects_bad_options_and_unsafe_output(self):
        for flags in [
            ("--source", "x=/"),
            ("--demo", "--only", "codex"),
            ("--events", self.root),
            ("--tz", "../bad"),
            ("--year", 1800),
            ("--author", "Someone"),
            ("--only", "kimi", "--no-discover"),
            ("--git", self.root / "missing"),
        ]:
            with self.subTest(flags=flags), self.assertRaises(SystemExit):
                self.cli(*flags)
        self.data.write_text("[]")
        with self.assertRaises(SystemExit):
            self.cli("--force", "--events", self.data)

    def test_empty_year_returns_nonzero_and_writes_nothing(self):
        self.assertEqual(self.cli("--no-discover"), 1)
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.data.exists())

    def test_explicit_sources_and_event_import(self):
        custom = self.root / "records.jsonl"
        custom.write_text(
            '{"timestamp":"2026-03-03","source":"cursor","session_id":"a","tools":["Read"]}\n'
        )
        source = self.root / "r.jsonl"
        source.write_text(
            '{"type":"event_msg","timestamp":"2026-06-02","payload":{"type":"task_started"}}\n'
        )
        self.assertEqual(
            self.cli("--no-discover", "--events", custom, "--source", f"codex={source}"), 0
        )
        report = json.loads(self.data.read_bytes())
        self.assertEqual(report["total"]["coding"], 2)
        self.assertEqual(report["total"]["tools"], 1)

    def test_script_digest_and_embedded_fonts(self):
        html = render(sample(2026))
        js = re.search(r"<script>(.*?)</script>", html, re.DOTALL)[1]
        digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", html)
        self.assertEqual(html.count("data:font/woff2;base64,"), 2)
        self.assertNotIn("http://localhost", html)

    def test_demo_is_reproducible_and_internally_consistent(self):
        first = sample(2024)
        self.assertEqual(first, sample(2024))
        self.assertEqual(
            sum(first["git"]["languages"].values()), first["git"]["added"] + first["git"]["removed"]
        )
        self.assertEqual(sum(first["total"]["months"]), first["total"]["sessions"])


class MergeTests(Sandbox):
    def report(self, source="claude"):
        book = Book(2026, "UTC")
        book.add(
            book.run(source, "s1"), "2026-02-04", turns=2, usage=Usage(30, 9, 10), tools=["edit"]
        )
        return book.report()

    def test_combine_recomputes_totals_and_unions_dates(self):
        docs = [self.report(), self.report("codex")]
        docs[0]["total"]["tokens"] = 999
        docs[1]["warnings"] = {"untrusted canary": 2}
        result = combine(docs, 2026, "UTC")
        self.assertEqual(result["total"]["tokens"], 78)
        self.assertEqual(len(result["total"]["days"]), 1)
        self.assertEqual(result["total"]["sessions"], 2)
        self.assertEqual(result["warnings"], {"Issues in source reports": 2})
        self.assertNotIn("canary", json.dumps(result))

    def test_merge_from_disk_with_discovery_disabled(self):
        file = self.root / "agent.json"
        file.write_text(json.dumps(self.report()))
        with patch("yearbook.cli.defaults", side_effect=AssertionError):
            self.assertEqual(self.cli("--merge", file), 0)
        self.assertEqual(json.loads(self.data.read_bytes())["total"], self.report()["total"])

    def test_rejects_unknown_labels_invalid_dates_and_incompatible_totals(self):
        for key, value in [
            ("name", "canary"),
            ("tokens", -100),
            ("days", {"2026-13-29": 1}),
            ("tools", True),
            ("months", [1]),
            ("models", {"canary": 39}),
            ("metered", 29),
        ]:
            single = self.report()
            single["sources"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                combine([single], 2026, "UTC")

    def test_git_calendar_merges_once_and_rejects_invalid_dates_and_counts(self):
        report = self.report()
        git = sample(2026)["git"]
        days = {"2026-03-02": git["commits"]}
        report["git"] = {**git, "days": days}
        self.assertEqual(combine([report], 2026, "UTC")["git"]["days"], days)
        for bad in ({"2025-03-02": git["commits"]}, {"2026-03-02": 0}, {"2026-03-02": 1}):
            report["git"]["days"] = bad
            with self.assertRaises(ValueError):
                combine([report], 2026, "UTC")

    def test_rejects_duplicate_and_conflicting_documents(self):
        doc = self.report()
        for values in [
            [doc, deepcopy(doc)],
            [{**doc, "year": 2025}],
            [{**doc, "zone": "Local time"}],
            [{**doc, "demo": True}],
        ]:
            with self.assertRaises(ValueError):
                combine(values, 2026, "UTC")
        git = sample(2026)["git"]
        with self.assertRaises(ValueError):
            combine([{**doc, "git": git}, {**self.report("kimi"), "git": git}], 2026, "UTC")


@unittest.skipUnless(shutil.which("git"), "Git not installed")
class GitTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "me@example.test")
        self.git("config", "user.name", "Sample Author")

    def git(self, *args, year=2026):
        dt = f"{year}-03-29T08:30:00Z"
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_AUTHOR_DATE=dt,
            GIT_COMMITTER_DATE=dt,
        )
        return subprocess.check_output(
            ["git", "-C", str(self.repo), *args], env=env, stderr=subprocess.DEVNULL
        )

    def test_real_git_rename_binary_filters_and_worktree(self):
        (self.repo / "before.py").write_text("one\ntwo\n")
        (self.repo / "readme.md").write_text("notes\n")
        (self.repo / "binary.py").write_bytes(b"\x00\x01\x02")
        (self.repo / "dist").mkdir()
        (self.repo / "dist/a.js").write_text("skip\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")
        self.git("mv", "before.py", "after name.py")
        self.git("commit", "-qm", "rename")
        (self.repo / "after name.py").write_text("one\n")
        self.git("commit", "-qam", "cut")
        (self.repo / "other.py").write_text("theirs\n")
        self.git("add", ".")
        self.git("commit", "-qm", "other", "--author", "Someone <notme@example.test>")
        self.git("worktree", "add", "-q", "-b", "alias", str(self.root / "copy"))
        before = self.git("status", "--porcelain")
        b = Book(2026, "UTC")
        scan_git(b, [self.root], 1, [])
        self.assertEqual(b.problems, {})
        self.assertEqual(b.git["scanned"], 2)
        self.assertEqual(b.git["repositories"], 1)
        self.assertEqual(b.git["commits"], 3)
        self.assertEqual(b.git["days"], {"2026-03-29": 3})
        self.assertEqual((b.git["added"], b.git["removed"]), (2, 1))
        self.assertEqual(b.git["textAdded"], 4)
        self.assertEqual(b.git["languages"], {"Python": 3})
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_git_author_name_and_year_filter(self):
        (self.repo / "a.ts").write_text("old\n")
        self.git("add", ".")
        self.git("commit", "-qm", "old", year=2025)
        (self.repo / "a.ts").write_text("old\nnew\n")
        self.git("commit", "-qam", "new", "--author", "Sample Author <alias@example.test>")
        b = Book(2026, "UTC")
        scan_git(b, [self.repo], 0, ["Sample Author"])
        self.assertEqual(b.git["commits"], 1)
        self.assertEqual(b.git["added"], 1)
        self.assertEqual(b.git["removed"], 0)

    def test_empty_history_and_sensible_code_filters(self):
        b = Book(2026, "UTC")
        scan_git(b, [self.repo], 0, [])
        self.assertEqual(b.git["commits"], 0)
        for name in (
            b"vendor/dep.c",
            b"generated/main.py",
            b"index.min.js",
            b"library.zip",
            b"README",
        ):
            self.assertIsNone(language(name))
        self.assertEqual(language(b"src/odd\tname.swift"), "Swift")
