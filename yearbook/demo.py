"""A deterministic, entirely fictional year for the public preview and tests."""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta
from random import Random

from .book import Book, Usage


def sample(year):
    book = Book(year, "UTC")
    rand = Random(724)
    months = (6, 7, 4, 7, 8, 10, 6, 5, 10, 9, 17, 11)
    hours = (1, 1, 0, 0, 0, 0, 1, 2, 3, 6, 8, 6, 4, 6, 5, 4, 6, 4, 4, 8, 12, 17, 8, 4)
    calendar_days = []
    # A few deliberate gaps make the demo calendar recognisably human.
    for m, weight in enumerate(months, 1):
        for d in range(1, calendar.monthrange(year, m)[1] + 1):
            day = datetime(year, m, d, tzinfo=book.zone)
            if rand.random() < (0.48 if day.weekday() >= 5 else 0.82) or (m == 11 and 3 <= d <= 22):
                calendar_days.extend([day] * weight)
    crew = (
        ("claude", 576, "Claude Sonnet", 134),
        ("codex", 392, "GPT Codex", 79),
        ("kimi", 182, "Kimi", 28),
        ("chatgpt", 107, "GPT", 0),
        ("opencode", 86, "DeepSeek", 17),
        ("lmstudio", 53, "Qwen", 0),
        ("ollama", 32, "Llama", 0),
    )
    for source, count, model, agents in crew:
        pool = calendar_days
        if source == "claude":
            pool = pool + [d for d in calendar_days if d.month <= 6] * 3
        elif source == "codex":
            pool = pool + [d for d in calendar_days if d.month >= 8] * 5
        for n in range(count + agents):
            start = rand.choice(pool) + timedelta(
                hours=rand.choices(range(24), hours)[0], minutes=rand.randrange(60)
            )
            run = book.run(
                source,
                n,
                child=n >= count,
                project=str(rand.randrange(38))
                if source in ("codex", "claude", "kimi", "opencode")
                else None,
            )
            tokens = Usage()
            if source != "chatgpt":
                incoming = rand.randrange(500, 180000)
                tokens = Usage(
                    incoming, rand.randrange(150, 9000), int(incoming * rand.uniform(0.1, 0.9))
                )
            tools = []
            if run.coding:
                tools = rand.choices(
                    ["Read", "Edit", "Bash", "web_search", "mcp__", "Agent"],
                    [36, 25, 22, 10, 5, 2],
                    k=rand.randint(1, 59),
                )
            book.add(run, start, turns=rand.randint(1, 13), usage=tokens, model=model, tools=tools)
        book.files[source] = count + agents
    book.git = {
        "commits": 826,
        "repositories": 34,
        "scanned": 40,
        "added": 148632,
        "removed": 58194,
        "textAdded": 179330,
        "textRemoved": 73849,
        "languages": {
            "TypeScript": 82511,
            "Python": 58693,
            "Swift": 29134,
            "CSS": 21122,
            "Rust": 15366,
        },
    }
    return book.report(demo=True)
