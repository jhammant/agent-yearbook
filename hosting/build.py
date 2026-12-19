"""Package two HTML shells. Only the explicit public share code can be featured."""

import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from yearbook.render import font, read  # noqa: E402


def build(payload=None):
    if payload is not None and not re.fullmatch("Y1[a-zA-Z0-9_-]{8,1200}", payload):
        raise ValueError("Use the approved public code, never a raw report")
    script = "\n".join(read(name + ".js") for name in ["art", "recap", "film", "score", "player"])
    script += "\n" + (HERE / "viewer.js").read_text(encoding="utf8")
    styles = (
        read("style.css") + read("movie.css") + (HERE / "viewer.css").read_text(encoding="utf8")
    )
    styles = styles.replace("$BRICOLAGE", font("bricolage")).replace("$DM", font("dm"))
    title = (
        "Jon’s 2026 in agents · Agent Yearbook"
        if payload
        else "Agent Yearbook · My year in AI development"
    )
    desc = (
        "See Jon’s AI coding year across five tools and make your own."
        if payload
        else "Play this shared recap and create your own local Agent Yearbook."
    )
    return (
        (HERE / "viewer.html")
        .read_text(encoding="utf8")
        .replace("$TITLE", title)
        .replace("$DESCRIPTION", desc)
        .replace("$COVER", "launch.png" if payload else "cover.png")
        .replace("$DIGEST", base64.b64encode(hashlib.sha256(script.encode()).digest()).decode())
        .replace("$FEATURE", json.dumps(payload))
        .replace("$LICENSES", read("Bricolage-OFL.txt") + "\n" + read("DM-Sans-OFL.txt"))
        .replace("$CSS", styles)
        .replace("$JS", script)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", type=Path, help="Only for the opt-in public launch edition")
    args = parser.parse_args()
    dist = ROOT / "dist/viewer"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "shared.html").write_text(build(), encoding="utf-8", newline="\n")
    if args.feature:
        (dist / "index.html").write_text(
            build(args.feature.read_text().strip()), encoding="utf-8", newline="\n"
        )
