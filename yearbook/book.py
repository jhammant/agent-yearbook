"""Aggregate only allowlisted counters. Identifiers never enter the output model."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

# Fixed labels are a privacy boundary, including for user-defined local models.
FAMILIES = (
    ("opus", "Claude Opus"),
    ("sonnet", "Claude Sonnet"),
    ("haiku", "Claude Haiku"),
    ("claude", "Claude"),
    ("codex", "GPT Codex"),
    ("gpt-oss", "GPT-OSS"),
    ("gpt", "GPT"),
    ("o1", "OpenAI o-series"),
    ("o3", "OpenAI o-series"),
    ("o4", "OpenAI o-series"),
    ("kimi", "Kimi"),
    ("moonshot", "Kimi"),
    ("gemini", "Gemini"),
    ("gemma", "Gemma"),
    ("qwen", "Qwen"),
    ("llama", "Llama"),
    ("devstral", "Devstral"),
    ("mistral", "Mistral"),
    ("deepseek", "DeepSeek"),
    ("minimax", "MiniMax"),
    ("glm", "GLM"),
    ("grok", "Grok"),
    ("phi-", "Phi"),
    ("nemotron", "Nemotron"),
)
SOURCES = {
    "claude": "Claude Code",
    "codex": "Codex",
    "kimi": "Kimi Code",
    "opencode": "OpenCode",
    "lmstudio": "LM Studio",
    "gemini": "Gemini CLI",
    "copilot": "Copilot CLI",
    "chatgpt": "ChatGPT",
    "claude-chat": "Claude",
    "ollama": "Ollama",
    "openai": "OpenAI API",
    "anthropic": "Anthropic API",
    "local": "Local models",
    "other": "Other agents",
    "cursor": "Cursor",
    "openclaw": "OpenClaw",
    "openwebui": "Open WebUI",
    "windsurf": "Windsurf",
    "cline": "Cline",
    "roo": "Roo Code",
    "pi": "Pi",
    "antigravity": "Antigravity",
    "llama.cpp": "llama.cpp",
    "mlx": "MLX",
    "openrouter": "OpenRouter",
    "vllm": "vLLM",
    "aider": "Aider",
    "continue": "Continue",
    "goose": "Goose",
    "cowork": "Claude Cowork",
}
CHATS = {
    "cowork",
    "openwebui",
    "llama.cpp",
    "mlx",
    "vllm",
    "openrouter",
    "chatgpt",
    "claude-chat",
    "lmstudio",
    "ollama",
    "local",
    "openai",
    "anthropic",
    "other",
}


def number(value: Any) -> int:
    return value if type(value) is int and 0 <= value < 2**53 else 0


def obj(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list:
    return value if isinstance(value, list) else []


def model_family(name: Any) -> str:
    if not isinstance(name, str) or not name or name.startswith("<"):
        return "Unlabelled"
    lower = name.lower()
    return next((label for key, label in FAMILIES if key in lower), "Other models")


def tool_kind(name: Any) -> str:
    key = name.lower().rsplit(".", 1)[-1] if isinstance(name, str) else ""
    if key.startswith("mcp__"):
        return "Integrations"
    if key in {
        "agent",
        "task",
        "spawn_agent",
        "delegate",
        "subagent",
        "launch_agent",
        "send_message",
        "wait_agent",
    }:
        return "Delegation"
    if re.search(r"edit|write_file|patch|replace|create_file|^write$|str_replace", key):
        return "Edits"
    if re.search(r"bash|shell|terminal|exec_command|command|^exec$|powershell|write_stdin", key):
        return "Terminal"
    if re.search(r"web|browser|fetch|internet", key):
        return "Web"
    if re.search(r"read|grep|glob|list|search|find|view|open_file|ls$|cat$", key):
        return "Reading & search"
    return "Other tools"


@dataclass(frozen=True)
class Usage:
    """Input includes cache reads and writes. Output includes reasoning."""

    incoming: int = 0
    outgoing: int = 0
    cached: int = 0
    unspecified: int = 0

    @property
    def total(self):
        return self.incoming + self.outgoing + self.unspecified

    @classmethod
    def from_counts(cls, incoming=0, outgoing=0, cached=0, total=0):
        incoming, outgoing = number(incoming), number(outgoing)
        return cls(
            incoming,
            outgoing,
            min(incoming, number(cached)),
            max(0, number(total) - incoming - outgoing),
        )

    def delta(self, before: Usage) -> Usage:
        if self.total < before.total:
            return self
        if self.total == before.total:
            return Usage()
        return Usage.from_counts(
            self.incoming - before.incoming,
            self.outgoing - before.outgoing,
            self.cached - before.cached,
            self.total - before.total,
        )


def api_usage(value: Any) -> Usage:
    u = obj(value)
    read = number(u.get("cache_read_input_tokens"))
    incoming = number(u.get("input_tokens", u.get("prompt_tokens")))
    # Anthropic reports cache hits and writes outside the base input.
    incoming += read + number(u.get("cache_creation_input_tokens"))
    details = obj(u.get("input_tokens_details", u.get("prompt_tokens_details")))
    cached = read or u.get("cached_input_tokens") or details.get("cached_tokens")
    return Usage.from_counts(
        incoming, u.get("output_tokens", u.get("completion_tokens")), cached, u.get("total_tokens")
    )


@dataclass
class Run:
    source: str
    child: bool
    coding: bool
    first: datetime | None = None
    metered: bool = False
    timed: bool = True
    project: int | None = None


@dataclass
class Totals:
    counts: Counter = field(default_factory=Counter)
    days: Counter = field(default_factory=Counter)
    models: Counter = field(default_factory=Counter)
    tools: Counter = field(default_factory=Counter)
    hours: list = field(default_factory=lambda: [0] * 24)
    months: list = field(default_factory=lambda: [0] * 12)
    projects: set = field(default_factory=set)

    def as_dict(self):
        return {
            **{
                k: self.counts[k]
                for k in (
                    "sessions",
                    "coding",
                    "agents",
                    "turns",
                    "tools",
                    "input",
                    "output",
                    "cached",
                    "tokens",
                    "metered",
                )
            },
            "days": dict(sorted(self.days.items())),
            "hours": self.hours,
            "months": self.months,
            "models": dict(self.models.most_common()),
            "toolKinds": dict(self.tools.most_common()),
            "projects": len(self.projects),
        }


class Book:
    def __init__(self, year: int, zone: str | None = None):
        self.year = year
        self.zone = timezone.utc if zone == "UTC" else ZoneInfo(zone) if zone else None
        self.sources: dict[str, Totals] = defaultdict(Totals)
        self.runs: dict[tuple, Run] = {}
        self.problems = Counter()
        self.files = Counter()
        self.git = None

    def moment(self, stamp: Any) -> datetime | None:
        try:
            if isinstance(stamp, str):
                if stamp.isdigit():
                    stamp = int(stamp)
                else:
                    dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=self.zone)
                    return dt.astimezone(self.zone)
            if type(stamp) in (int, float):
                return datetime.fromtimestamp(
                    stamp / 1000 if stamp > 10**11 else stamp, timezone.utc
                ).astimezone(self.zone)
        except (ValueError, OverflowError, OSError):
            pass
        return None

    def run(
        self,
        source: str,
        ident: Any,
        *,
        child: bool = False,
        coding: bool | None = None,
        project=None,
    ) -> Run:
        if source not in SOURCES:
            raise ValueError("Unknown source")
        key = (source, hash(str(ident)), child)
        if key not in self.runs:
            self.runs[key] = Run(source, child, source not in CHATS if coding is None else coding)
        run = self.runs[key]
        if project and isinstance(project, str):
            run.project = hash(project.rstrip("/\\"))
        return run

    def add(self, run: Run, stamp, *, turns=0, tools=(), usage=None, model=None, timed=True):
        when = stamp if isinstance(stamp, datetime) else self.moment(stamp)
        if when is None:
            self.problems["Missing or invalid timestamps"] += 1
            return
        if when.year != self.year:
            return
        if run.first is None or when < run.first:
            run.first = when
            run.timed = timed
        stats = self.sources[run.source]
        # Days count active events. Session starts are finalized separately.
        day = when.date().isoformat()
        stats.days[day] += 1
        stats.counts["turns"] += number(turns)
        for name in tools:
            stats.tools[tool_kind(name)] += 1
            stats.counts["tools"] += 1
        if usage and usage.total:
            run.metered = True
            stats.counts["input"] += usage.incoming
            stats.counts["output"] += usage.outgoing
            stats.counts["cached"] += usage.cached
            stats.counts["tokens"] += usage.total
            stats.models[model_family(model)] += usage.total

    def report(self, *, demo=False):
        # Copy counts so reporting is idempotent. Sessions can span a year boundary.
        joined = Totals()
        sources = {}
        for k, stats in self.sources.items():
            sources[k] = Totals(stats.counts.copy(), stats.days, stats.models, stats.tools)
            joined.days.update(stats.days)
            joined.counts.update(stats.counts)
            joined.models.update(stats.models)
            joined.tools.update(stats.tools)
        for run in self.runs.values():
            if not run.first:
                continue
            for stats in (sources[run.source], joined):
                if run.metered:
                    stats.counts["metered"] += 1
                if run.project is not None:
                    stats.projects.add((run.source, run.project))
                if run.child:
                    stats.counts["agents"] += 1
                    continue
                stats.counts["sessions"] += 1
                stats.counts["coding"] += int(run.coding)
                if run.timed:
                    stats.hours[run.first.hour] += 1
                stats.months[run.first.month - 1] += 1
        return {
            "version": 1,
            "year": self.year,
            "demo": demo,
            "zone": str(self.zone or "Local time"),
            "total": joined.as_dict(),
            "sources": [
                {"name": SOURCES[k], **v.as_dict()}
                for k, v in sorted(
                    sources.items(), key=lambda kv: (-kv[1].counts["sessions"], kv[0])
                )
            ],
            "git": self.git,
            "warnings": dict(self.problems),
            "files": {SOURCES[k]: v for k, v in self.files.items()},
        }
