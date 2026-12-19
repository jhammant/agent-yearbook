"""Optional end-to-end checks against a real generated file (requires Playwright)."""

import argparse
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

DEFAULT_SIZES = ((1440, 900), (390, 844), (1280, 720), (820, 1180), (320, 568), (768, 1024))
ROOT = Path(__file__).resolve().parents[1]


def build(directory, program, options):
    result = directory / "demo.html"
    subprocess.run(
        [sys.executable, *program, *options, "--year", "2026", "--output", str(result), "--force"],
        cwd=ROOT,
        check=True,
    )
    return result


def check(browser, path, dimensions, directory, *, is_demo):
    width, height = dimensions
    context = browser.new_context(
        viewport={"width": width, "height": height},
        # WebKit refuses even file:// navigation in network emulation mode.
        offline=browser.browser_type.name != "webkit",
        reduced_motion="reduce",
        has_touch=width < 500,
    )
    context.route("http://**", lambda route: route.abort())
    context.route("https://**", lambda route: route.abort())
    page = context.new_page()
    page.set_default_timeout(60000)
    errors = []
    requests = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.on(
        "request",
        lambda r: requests.append(r.url) if r.url.startswith(("http:", "https:")) else None,
    )
    page.goto(path.resolve().as_uri(), wait_until="load", timeout=60000)
    page.evaluate("document.fonts.ready")
    assert not errors, errors
    assert page.evaluate('document.fonts.check("800 60px Display")')
    assert page.locator("#demoFlag").is_visible() == is_demo
    count = page.locator("#timeline button").count()
    assert count >= 2
    assert page.locator("#prev").is_disabled()
    page.get_by_role("button", name="Play my year", exact=True).click()
    page.get_by_role("button", name="Pause story", exact=True).click()
    assert page.locator("#position").inner_text().startswith("02")
    page.keyboard.press("Home")
    for i in range(count):
        if i:
            page.keyboard.press("ArrowRight")
        assert page.locator("#timeline .current").get_attribute("data-chapter") == str(i)
        assert page.locator("#stage .copy").inner_text().strip()
        assert not page.locator("#stage").get_by_text("NaN", exact=False).count()
        sizes = page.evaluate("""()=>[document.documentElement.scrollWidth,
             document.documentElement.scrollHeight,
             ...Array.from(document.querySelectorAll('header, #transport, .visual, .copy, h1, h2, .big'))
               .filter(el=>el.offsetWidth && el.scrollWidth>el.offsetWidth+3).map(el=>el.className||el.tagName)]""")
        assert sizes[0] <= width + 1 and len(sizes) == 2, (width, height, i, sizes)
        if is_demo:
            assert sizes[1] <= height + 1, (width, height, i, sizes)
        if page.locator('[data-action="tokens"]').count():
            page.locator('[data-action="tokens"]').click()
            assert page.locator('[data-action="tokens"]').get_attribute("aria-pressed") == "true"
            page.locator('[data-action="sessions"]').click()
        assert not errors, errors
    assert page.locator("#next").is_disabled()
    page.locator("#home").click()
    page.locator("#timeline button").nth(1).click()
    page.keyboard.press("ArrowLeft")
    assert page.locator("#prev").is_disabled()
    if is_demo:
        page.locator('[data-action="install"]').click()
        assert "agent-yearbook" in page.locator("#cmd").inner_text()
        page.keyboard.press("Escape")
    page.locator("#stats").click()
    assert page.locator("#popup").is_visible()
    assert page.locator("table").count() >= 1
    if is_demo and width == 1440:
        with page.expect_download() as saved:
            page.locator('[data-action="data"]').click()
        assert saved.value.suggested_filename.endswith(".json")
    page.locator("#dismiss").click()
    page.locator("#share").click()
    page.wait_for_function(
        """()=>document.getElementById("preview").getContext("2d").getImageData(1,1,1,1).data[3]===255"""
    )
    if width in (1440, 390):
        with page.expect_download() as saved:
            page.locator('[data-action="png"]').click()
        card = directory / "card.png"
        saved.value.save_as(card)
        binary = card.read_bytes()
        assert binary[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">II", binary[16:24]) == (1080, 1350)
        assert len(binary) > 15000
        if page.locator('[data-action="lineup"]').count():
            page.locator('[data-action="lineup"]').click()
            with page.expect_download() as saved:
                page.locator('[data-action="png"]').click()
            assert saved.value.suggested_filename.endswith("-tools.png")
            saved.value.save_as(card)
            assert card.read_bytes() != binary
            assert struct.unpack(">II", card.read_bytes()[16:24]) == (1080, 1350)
    page.locator('#popup [data-action="video"]').click()
    page.locator(".screen canvas").wait_for()
    # Wait for image decoding before seeking. Reduced motion never autoplays.
    page.wait_for_function("""()=>document.querySelector('.cuts button[aria-pressed]')""")
    jumps = page.locator(".cuts button")
    jumps.last.click()
    assert float(page.locator(".movie input").input_value()) > (jumps.count() - 1) * 4
    assert "/Y1" in page.locator(".alternatives a").get_attribute("href")
    page.locator(".screen").click()
    page.locator(".screen.showing").wait_for()
    page.locator(".transport").click()
    assert page.locator(".screen").get_attribute("aria-label") == "Play video"
    assert page.evaluate("document.documentElement.scrollWidth") <= width + 1
    page.keyboard.press("Escape")
    assert not page.locator("#popup").is_visible()
    assert not errors, errors
    assert not requests, "A report attempted an external request"
    print(f"Passed {width} × {height} · {count} chapters · offline", flush=True)
    context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", choices=["chromium", "webkit", "firefox"], default="chromium")
    parser.add_argument("--app", type=Path)
    parser.add_argument(
        "--file", type=Path, help="Optional real generated report. No screenshots retained."
    )
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
        root = Path(tmp)
        program = [str(args.app.resolve())] if args.app else ["-m", "yearbook"]
        browser = getattr(api, args.browser).launch(timeout=90000)
        try:
            sizes = DEFAULT_SIZES[:2] if args.quick else DEFAULT_SIZES
            if args.file:
                for size in sizes:
                    check(browser, args.file, size, root, is_demo=False)
                return
            demo = build(root, program, ["--demo"])
            for size in sizes:
                check(browser, demo, size, root, is_demo=True)
            small = root / "one.jsonl"
            small.write_text(
                '{"timestamp":"2026-02-02T11:01:45Z","session_id":"a","source":"local"}\n'
            )
            path = build(root, program, ["--no-discover", "--events", str(small)])
            check(browser, path, (390, 844), root, is_demo=False)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
