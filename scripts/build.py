"""Build a reproducible, self-contained Python zip application using an allowlist."""

import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT / "dist/agent-yearbook.pyz"
    target.parent.mkdir(exist_ok=True)
    members = {
        "__main__.py": b"from yearbook.cli import main\nraise SystemExit(main())\n",
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
    }
    for pattern in (
        "yearbook/*.py",
        "yearbook/assets/*.js",
        "yearbook/assets/*.woff2",
        "yearbook/assets/*.css",
        "yearbook/assets/index.html",
        "yearbook/assets/*-OFL.txt",
    ):
        for p in ROOT.glob(pattern):
            members[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    with zipfile.ZipFile(target, "w") as output:
        for name, contents in sorted(members.items()):
            output.writestr(zipfile.ZipInfo(name), contents, compress_type=zipfile.ZIP_DEFLATED)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_name("SHA256SUMS").write_text(f"{digest}  {target.name}\n", encoding="ascii")
    print(f"Built {target.name} ({target.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
