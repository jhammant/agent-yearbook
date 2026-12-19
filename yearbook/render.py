"""Build a single offline file. No CDN, local server, app account or telemetry."""

import base64
import hashlib
import json
from importlib.resources import files


def asset(name):
    return files("yearbook").joinpath("assets").joinpath(name)


def read(name):
    return asset(name).read_text(encoding="utf-8")


def font(name):
    return base64.b64encode(asset(name + ".woff2").read_bytes()).decode("ascii")


def render(report):
    js = "\n".join(
        read(name + ".js") for name in ("art", "recap", "film", "score", "player", "story")
    )
    digest = base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode("ascii")
    css = (
        (read("style.css") + read("movie.css"))
        .replace("$BRICOLAGE", font("bricolage"))
        .replace("$DM", font("dm"))
    )
    serialized = json.dumps(report, ensure_ascii=True, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    notices = read("Bricolage-OFL.txt") + "\n" + read("DM-Sans-OFL.txt")
    return (
        read("index.html")
        .replace("$YEAR", str(report["year"]))
        .replace("$DIGEST", digest)
        .replace("$CSS", css)
        .replace("$JS", js)
        .replace("$LICENSES", notices)
        .replace("$DATA", serialized)
    )
