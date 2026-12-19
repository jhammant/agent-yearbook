# Contributing

The simplest way to support a new tool is often to emit the [event format](docs/imports.md). A native reader makes sense when a client already stores stable, dated history in a well-known location.

## Run locally

Python 3.10+ runs the app. Python 3.14+ is recommended for Zstandard. Git is required for Git tests. The CLI has no runtime packages to install.

```bash
python3 -m yearbook --demo --open
python3 -m unittest discover -s tests
python3 scripts/build.py
python3 dist/agent-yearbook.pyz --demo --output dist/demo.html --force
```

Optional lint and browser checks use a virtual environment. The browser check builds only fictional data by default, exercises the packaged application and blocks network requests.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
ruff check .
ruff format --check .
python scripts/check_browser.py --app dist/agent-yearbook.pyz
```

For WebKit, run `python -m playwright install webkit` followed by `python scripts/check_browser.py --browser webkit --quick`. To rebuild the README cover and public demo, run `python scripts/demo_site.py`. It always passes `--demo` and writes the static site under `dist/site`.

## Add a reader

1. Use small synthetic fixtures. Include an incomplete record, a duplicated event, a year boundary and a value that must stay private. Avoid fixtures copied from real sessions.
2. Translate source semantics into `Book.run` and `Book.add`. Count a main conversation once and represent children separately. Identify cumulative usage before summing counters. Use `Usage.from_counts` with input including cache reads and writes. Never infer token counts from character counts.
3. Register a fixed source label in `yearbook/book.py`. Keep private identifiers out of output, exceptions, warning labels and filenames. Use the bounded readers in `yearbook/streams.py` or read-only database access.
4. Add discovery in `yearbook/cli.py`, tests under `tests` and a note in [imports](docs/imports.md) and [counting](docs/counting.md). Use `--no-discover --source name=path` when testing one format.
5. Run the suite. Keep the CLI usable without an account, a telemetry endpoint, a running browser or a package install.

Use Conventional Commits and focused pull requests. Describe what was verified, including any client versions you could only test with simulated data.

## Video and sharing

The full browser suite covers the offline movie controls. Run with Node.js installed to exercise the compact link codec in the Python suite. Keep the tool list in `yearbook/assets/recap.js` append-only. Existing links refer to tools by number. A new wire format needs a separate version marker and a decoder for older links.

`hosting/build.py` produces the generic browser viewer. `hosting/prepare.py` packages the optional Lambda infrastructure with the same validator. The release package only includes the offline app. [Hosting notes](hosting/README.md)
