"""Merge independent aggregate exports without reintroducing arbitrary text."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date

from .book import FAMILIES, SOURCES, Totals
from .gitstats import CODE

KNOWN_WARNINGS = {
    "Missing or invalid timestamps",
    "Unreadable directories",
    "Damaged Zstandard archives",
    "Compressed files skipped (use Python 3.14+ or install zstd)",
    "Oversized records",
    "Malformed records",
    "Unreadable or incompatible files",
    "Malformed OpenCode parts",
    "Malformed OpenCode messages",
    "Incompatible OpenCode databases",
    "Unreadable OpenCode databases",
    "Unrecognized conversation exports",
    "Events missing an ID or timestamp",
    "Unreadable chat exports",
    "Unreadable event files",
    "Unreadable Git directories",
    "Git repositories without a configured email",
    "Git histories skipped",
    "No Git repositories found",
    "Commits missing line counts",
}
MODELS = {name for _, name in FAMILIES} | {"Other models", "Unlabelled"}
TOOLS = {
    "Edits",
    "Terminal",
    "Other tools",
    "Web",
    "Integrations",
    "Reading & search",
    "Delegation",
}
COUNTS = (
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
    "projects",
)


def _require(value):
    if not value:
        raise ValueError("Incompatible report")


def _count(n):
    _require(type(n) is int and 0 <= n < 2**53)
    return n


def _counter(values, allowed):
    _require(isinstance(values, dict) and values.keys() <= allowed)
    return {key: _count(v) for key, v in values.items()}


def _sum(stats, row, year):
    for key in COUNTS:
        stats.counts[key] = _count(stats.counts[key] + _count(row[key]))
    _require(row["coding"] <= row["sessions"] and row["cached"] <= row["input"])
    _require(row["metered"] <= row["sessions"] + row["agents"])
    _require(row["tokens"] >= row["input"] + row["output"])
    for key, counts in (("months", stats.months), ("hours", stats.hours)):
        _require(isinstance(row[key], list))
        for i, (a, b) in enumerate(zip(counts, row[key], strict=True)):
            counts[i] = _count(a + _count(b))
    _require(sum(row["months"]) == row["sessions"] and sum(row["hours"]) <= row["sessions"])
    for key, v in row["days"].items():
        day = date.fromisoformat(key)
        _require(day.year == year and key == day.isoformat())
        stats.days[key] += _count(v)
    stats.models.update(_counter(row["models"], MODELS))
    stats.tools.update(_counter(row["toolKinds"], TOOLS))
    _require(
        sum(row["models"].values()) == row["tokens"]
        and sum(row["toolKinds"].values()) == row["tools"]
    )


def _finish(stats):
    return {**stats.as_dict(), "projects": stats.counts["projects"]}


def combine(reports, year, zone):
    """Accept only versioned reports. Recompute the total from validated rows."""
    names = set(SOURCES.values())
    total = Totals()
    sources = {}
    warnings = Counter()
    files = Counter()
    git = None
    fingerprints = set()
    for report in reports:
        _require(report["version"] == 1 and report["year"] == year and report["zone"] == zone)
        _require(report["demo"] is False)
        fingerprint = json.dumps([report["sources"], report["git"]], sort_keys=True)
        _require(fingerprint not in fingerprints)
        fingerprints.add(fingerprint)
        for row in report["sources"]:
            name = row["name"]
            _require(name in names)
            _sum(sources.setdefault(name, Totals()), row, year)
            _sum(total, row, year)
        if report["git"] is not None:
            if git is not None:
                raise ValueError("Use a single Git report to avoid duplicated commits")
            info = report["git"]
            git = {
                key: _count(info[key])
                for key in (
                    "commits",
                    "repositories",
                    "scanned",
                    "added",
                    "removed",
                    "textAdded",
                    "textRemoved",
                )
            }
            if "days" in info:
                days = {}
                for key, value in info["days"].items():
                    day = date.fromisoformat(key)
                    _require(day.year == year and day.isoformat() == key and _count(value) > 0)
                    days[key] = value
                _require(sum(days.values()) == git["commits"])
                git["days"] = days
            git["languages"] = _counter(info["languages"], set(CODE))
        files.update(_counter(report["files"], names))
        for label, n in report["warnings"].items():
            warnings[label if label in KNOWN_WARNINGS else "Issues in source reports"] += _count(n)
    return {
        "version": 1,
        "year": year,
        "demo": False,
        "zone": zone,
        "total": _finish(total),
        "sources": [
            {"name": name, **_finish(v)}
            for name, v in sorted(
                sources.items(), key=lambda kv: (-kv[1].counts["sessions"], kv[0])
            )
        ],
        "git": git,
        "warnings": dict(warnings),
        "files": dict(files),
        "merged": len(reports),
    }


def from_files(paths, book, base):
    reports = []
    for path in paths:
        if not path.is_file() or path.stat().st_size > 8 * 1024**2:
            raise ValueError("Expected an aggregate JSON file")
        reports.append(json.loads(path.read_bytes()))
    if base["sources"] or base["git"] is not None or base["warnings"]:
        reports.append(base)
    return combine(reports, book.year, str(book.zone or "Local time"))
