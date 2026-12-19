# Agent Yearbook

**A year in review for your AI coding tools.** Turn local histories, chat exports and Git activity into one illustrated story you can play, swipe through and save. Runs on your computer with no API keys, telemetry or hosted dashboard.

[**Watch Jon’s year**](https://yearbook.hammantlabs.com/JON2026) · [**Play the demo**](https://jhammant.github.io/agent-yearbook/) · [Download the Python app](https://github.com/jhammant/agent-yearbook/releases/latest/download/agent-yearbook.pyz) · [How the numbers work](docs/counting.md)

[![Agent Yearbook demo cover with three illustrated terminals](docs/cover.png)](https://jhammant.github.io/agent-yearbook/)

## Make yours

With [uv](https://docs.astral.sh/uv/) and Git installed, run this in a folder where you want to keep the report.

```bash
uvx --python 3.14 --from git+https://github.com/jhammant/agent-yearbook@v1.2.0 agent-yearbook --open
```

Prefer a single download? Save [agent-yearbook.pyz](https://github.com/jhammant/agent-yearbook/releases/latest/download/agent-yearbook.pyz) and run it with Python 3.10 or newer. Python 3.14+ includes support for compressed Codex histories. Older interpreters can use the `zstd` command.

```bash
python3 agent-yearbook.pyz --open
```

The default scan reads supported local histories for the current calendar year. Git and chat exports are opt-in. The resulting `yearbook-YEAR.html` works offline and includes its fonts, artwork and charts. Press **Space** to play or pause. Swipe, use the arrow keys or jump to any chapter.

- **All stats** breaks down each source, the token coverage, cached input, model families, tool calls and missing data.
- **Share → Video & interactive link** plays every available chapter as one animated film with original music. Save the whole video, copy a public link or make a shorter link. You can also save a 1080 × 1350 PNG or copy the highlights. [See the sharing guide](docs/sharing.md).
- **Demo** uses fictional activity and reads no personal histories.

## Bring your stack

| Source | How to include it |
| --- | --- |
| Claude Code, Codex, Kimi Code | Discovered automatically, including supported compressed archives and subagent logs |
| OpenCode, Gemini CLI, Copilot CLI, OpenClaw, Pi | Local SQLite or session logs |
| Claude Cowork, Aider | Local macOS Cowork transcripts and dated Aider chat history |
| LM Studio | Local conversations with generation statistics where available |
| ChatGPT, Claude, Open WebUI | Pass an export with `--chat` |
| Ollama, OpenAI API, Anthropic API | Pass timestamped responses with `--events` |
| Cursor, MLX, llama.cpp, vLLM or another tool | Convert usage into the [small event format](docs/imports.md) |
| Git | Pass a trusted repo or parent folder with `--git` |

Read [the format and path guide](docs/imports.md) for the supported versions, fields and limitations. Your recap can only cover history that still exists. There’s no browser scraping or cloud account sync.

### Examples

Use the downloaded app below, or substitute `python3 -m yearbook` from a clone. On Windows, use `py` if that is your Python launcher.

```bash
# Try the story without touching real data.
python3 agent-yearbook.pyz --demo --open

# Include commits authored with your Git email. Search two folder levels.
python3 agent-yearbook.pyz --git ~/dev --year 2026 --open

# Add chat exports and local inference alongside discovered histories.
python3 agent-yearbook.pyz --chat chatgpt.zip --chat claude.zip --events ollama.jsonl -o combined.html

# Read only the given files. Add --only codex instead of --no-discover
# to include your default Codex history as well.
python3 agent-yearbook.pyz --no-discover --source claude=./backup --events usage.jsonl -o selected.html
```

### More than one computer

Export counts on each machine with the **same year and time zone**. Move only the aggregate JSON files, then merge them on either device.

```bash
# Laptop
python3 agent-yearbook.pyz --tz UTC --year 2026 --json laptop.json -o laptop.html

# Workstation
python3 agent-yearbook.pyz --tz UTC --year 2026 --json workstation.json -o workstation.html

# Either machine
python3 agent-yearbook.pyz --tz UTC --year 2026 --merge laptop.json --merge workstation.json -o year.html --open
```

Use independent histories. Merging disables discovery and rejects exact duplicate exports. Partially synced histories can still overlap because the exports omit session IDs. Include Git on just one machine. You can also use one `--merge` input to rebuild a report without rescanning.

## What the numbers mean

Sessions count main threads with activity in the selected year. Subagents are separate recorded child runs. A coding session means a thread in a coding tool or a custom event marked as coding. Automated tasks count. A single conversation may span many days.

Active days combine dated AI activity and optional Git commits. A day with both counts once. The calendar shows the breakdown. Claude Code and Codex history can fill gaps after transcripts expire.

Token totals use provider-reported usage, including cache reads. A source without usage records can still contribute sessions. Git additions and removals cover matching authors’ commits, including work done by hand. They cannot establish which lines came from AI.

[Read the counting rules](docs/counting.md) for examples of deduplication, coverage and Git filtering.

## Privacy

Generation runs locally. Installation may download the program and Python. The app never needs a provider login or sends transcripts to a model. It drops prompt text, code, project names, file paths, raw tool and model identifiers, email addresses and session IDs from the output.

**Keep HTML and JSON private.** They include activity dates, time patterns and tool totals. Review the preview before sharing. Public links include usage patterns and tool names. A short link stores a copy of the selected totals. [What is shared](docs/sharing.md). [Privacy and security notes](SECURITY.md)

## Develop

```bash
git clone https://github.com/jhammant/agent-yearbook.git
cd agent-yearbook
python3 -m yearbook --demo --open
python3 -m unittest discover -s tests
python3 scripts/build.py
```

The runtime uses the Python standard library. [Contributing](CONTRIBUTING.md) covers the optional browser suite and new readers. If your tool is missing, open an issue with a **fictional** example showing its event shape.

MIT © Jon Hammant. [Bricolage Grotesque](yearbook/assets/Bricolage-OFL.txt) and [DM Sans](yearbook/assets/DM-Sans-OFL.txt) are included under the SIL Open Font License.
