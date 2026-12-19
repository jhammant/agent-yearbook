"""Bounded readers for local files. No path, error text or raw record is reported."""

from __future__ import annotations

import gzip
import json
import os
import shutil
import subprocess
import zlib
from contextlib import contextmanager
from pathlib import Path
from zipfile import BadZipFile

from .book import Book

try:
    from compression import zstd
except ImportError:  # Python 3.10–3.13 or builds without libzstd
    zstd = None

LINE_LIMIT = 32 * 1024**2
DOC_LIMIT = 512 * 1024**2
BAD_DATA = (
    OSError,
    EOFError,
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    AttributeError,
    OverflowError,
    RecursionError,
    BadZipFile,
    zlib.error,
)
if zstd is not None:
    BAD_DATA += (zstd.ZstdError,)


def walk(root: Path, book: Book, *, include_claude=False):
    if root.is_symlink() or not root.exists():
        return
    if root.is_file():
        yield root
        return

    def unreadable(_):
        book.problems["Unreadable directories"] += 1

    for directory, folders, names in os.walk(root, onerror=unreadable):
        folders[:] = sorted(
            d for d in folders if not d.startswith(".") or (include_claude and d == ".claude")
        )
        for name in sorted(names):
            if not name.startswith("."):
                p = Path(directory) / name
                if not p.is_symlink() and p.is_file():
                    yield p


@contextmanager
def binary(path: Path, book: Book):
    if path.suffix == ".zst":
        if zstd is not None:
            with zstd.open(path, "rb") as f:
                yield f
        elif shutil.which("zstd"):
            with subprocess.Popen(
                ["zstd", "-qdc", "--", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            ) as proc:
                try:
                    yield proc.stdout
                finally:
                    proc.stdout.close()
                    if proc.wait() != 0:
                        book.problems["Damaged Zstandard archives"] += 1
        else:
            book.problems["Compressed files skipped (use Python 3.14+ or install zstd)"] += 1
            yield None
    elif path.suffix == ".gz":
        with gzip.open(path, "rb") as f:
            yield f
    else:
        with path.open("rb") as f:
            yield f


def rows(path: Path, book: Book, *, keep=None):
    with binary(path, book) as stream:
        if stream is None:
            return
        while line := stream.readline(LINE_LIMIT + 1):
            if len(line) > LINE_LIMIT:
                relevant = not keep or keep(line)
                while line and not line.endswith(b"\n"):
                    line = stream.readline(LINE_LIMIT)
                if relevant:
                    book.problems["Oversized records"] += 1
                continue
            if keep and not keep(line):
                continue
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError
            except (ValueError, RecursionError):
                book.problems["Malformed records"] += 1
                continue
            yield record


def document(path: Path):
    if path.stat().st_size > DOC_LIMIT:
        raise ValueError("Oversized document")
    with path.open("rb") as f:
        return json.load(f)


def read_file(book, source, path, reader, *args):
    try:
        reader(path, book, *args)
        book.files[source] += 1
    except BAD_DATA:
        book.problems["Unreadable or incompatible files"] += 1
