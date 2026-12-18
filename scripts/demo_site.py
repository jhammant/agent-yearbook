"""Generate the public demo from synthetic input only."""

import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "dist" / "site"
HOST = "https://jhammant.github.io/agent-yearbook/"


def main():
    SITE.mkdir(exist_ok=True, parents=True)
    target = SITE / "index.html"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "yearbook",
            "--year",
            "2026",
            "--demo",
            "--force",
            "--output",
            str(target),
        ],
        cwd=ROOT,
        check=True,
    )
    markup = target.read_text(encoding="utf-8")
    assert '"demo":true' in markup
    meta = f"""<meta property="og:title" content="Agent Yearbook · Your year in AI development">
  <meta property="og:description" content="Recap coding sessions, subagents, tokens and Git activity across your AI tools. Try the fictional demo, then build your own locally.">
  <meta property="og:image" content="{HOST}cover.png">
  <meta property="og:url" content="{HOST}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="canonical" href="{HOST}">"""
    target.write_text(markup.replace("</head>", meta + "\n</head>"), encoding="utf-8", newline="\n")
    (SITE / ".nojekyll").touch()
    with sync_playwright() as api:
        browser = api.chromium.launch(timeout=90000)
        page = browser.new_page(
            viewport={"width": 1440, "height": 900}, offline=True, reduced_motion="reduce"
        )
        page.goto(target.resolve().as_uri(), timeout=60000)
        page.evaluate("document.fonts.ready")
        assert page.locator("#demoFlag").is_visible()
        assert page.locator("#timeline button").count() == 10
        image = page.screenshot(path=str(SITE / "cover.png"))
        (ROOT / "docs" / "cover.png").write_bytes(image)
        browser.close()
    print("Public demo built from fictional data only.")


if __name__ == "__main__":
    main()
