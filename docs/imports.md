# Connect your tools

Examples use `python3 -m yearbook` from a checkout. Replace that prefix with `python3 agent-yearbook.pyz` for the downloadable app. The same options work with the installed `agent-yearbook` command.

## Automatic readers

These locations are relative to your home directory. They are local file formats, not provider promises. A provider update can change what is available.

| `--source` name | Default location | What the reader uses |
| --- | --- | --- |
| `claude` | `~/.claude/projects` and `~/.claude/session-backup/claude` | Main transcripts and agent JSONL files. Missing history can also be recovered from `history.jsonl` and `stats-cache.json` under the same configuration directory. Honors `CLAUDE_CONFIG_DIR`. |
| `codex` | `~/.codex/sessions` and `~/.codex/archived_sessions` | Rollout JSONL, including Zstandard archives, with `history.jsonl` for missing sessions. Honors `CODEX_HOME`. |
| `kimi` | `~/.kimi-code/sessions` and `~/.kimi/sessions` | `wire.jsonl`, including per-agent directories, current usage records and older status updates |
| `opencode` | `~/.local/share/opencode/opencode.db` | Read-only SQLite, classic and v2 message tables. Honors `XDG_DATA_HOME`. |
| `lmstudio` | `~/.lmstudio/conversations` | Conversation JSON, selected versions and generation stats |
| `gemini` | `~/.gemini/tmp` | JSON session files in `chats` folders |
| `copilot` | `~/.copilot/session-state` | Copilot CLI `events.jsonl` |
| `cowork` | `~/Library/Application Support/Claude/local-agent-mode-sessions` | macOS Cowork transcripts under the session’s hidden Claude projects directory. The mirrored audit stream is skipped. |
| `pi` | `~/.pi/agent/sessions` | Pi user and assistant messages, calls and recorded token counts |
| `aider` | `~/.aider.chat.history.md` | Dated chat blocks with at least one prompt. Pass other history files explicitly. |
| `openclaw` | `~/.openclaw/agents` | Message JSONL under `sessions` |

An optional [Claude History MCP](https://github.com/jhammant/ClaudeHistoryMCP) index can restore dates and sessions missing from both transcripts and input history. Pass the file explicitly. Only Claude main thread identifiers, timestamps and message roles are queried.

```bash
python3 -m yearbook --source claude="$HOME/.claude-history-mcp/history.db"
```

The transcript readers recognize plain, gzip and Zstandard JSONL. Use Python 3.14+ with [Zstandard support](https://docs.python.org/3.14/library/compression.zstd.html) or install the `zstd` command. Keep the original filenames and directory structures when importing archives. The app skips symlinked files and directories.

```bash
# Limit discovery to two native readers.
python3 -m yearbook --only claude --only codex

# Add another machine’s transcript directory to the default locations.
python3 -m yearbook --source kimi=/mnt/backup/kimi/sessions -o combined.html

# Use only specific histories. Quote paths that contain spaces.
python3 -m yearbook --no-discover --source "lmstudio=/path/to/My Conversations" --source opencode=/path/to/opencode.db
```

CLI and consumer chat histories are separate. A Codex login through ChatGPT does not provide a ChatGPT web transcript. The app does not access cookies, passwords, OAuth storage or browser sessions.

## Chat exports

Request an export from [ChatGPT](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data), [Claude](https://support.claude.com/en/articles/9450526-export-your-claude-data) or [Open WebUI](https://github.com/open-webui/docs/blob/main/docs/features/chat-conversations/data-controls/import-export.md). Account and workspace availability varies. Keep these archives private.

```bash
python3 -m yearbook --no-discover --chat chatgpt.zip --chat claude.zip --chat open-webui.json
```

You can pass a direct JSON file, a directory or a ZIP. The directory and ZIP readers select `conversations.json` and numbered shards such as `conversations-000.json`. The ZIP reader streams the selected members directly, without extracting attachments. Password-protected archives are unsupported. Conversation documents and the selected uncompressed ZIP members are limited to 512 MiB. Split larger exports into separate JSON files and repeat `--chat`.

ChatGPT exports with a mapping use the parent chain from the current node. Open WebUI uses the active history branch. If there is no current node, the reader considers all supplied nodes. Claude exports use `chat_messages`. Chats contribute to overall sessions and are shown separately from coding tools. Many exports contain no usage figures.

## Ollama and API responses

Use `--events` for an array of JSON objects, one JSON object, or JSON Lines with one record per line. JSON Lines is preferable for large logs. Each line is limited to 32 MiB. The suffix `.json` selects the document reader.

- [Ollama](https://docs.ollama.com/api/chat) final responses with `created_at`, `prompt_eval_count` and `eval_count` are accepted directly. A timestamp-free prompt history cannot be assigned to a year. If your client stores only text, preserve usage metadata on future requests.
- OpenAI Chat Completions and Responses objects can supply `created` or `created_at`, `id` and `usage`. Use final responses. Send one record per response, not streaming fragments.
- Anthropic message responses need a timestamp supplied by your client and an ID. The reader handles separate cache-read and cache-write fields.

If your application has a conversation ID, supply it as `session_id`. Without one, a response ID or final Ollama timestamp stands in for a session. That can mean **one session per API request**. Avoid including the same requests through both your coding client and its inference server.

## A small event format for everything else

You can adapt another local tool without sending the program message text. Only a timestamp and a stable session identifier are required.

```json
{
  "source": "local",
  "kind": "coding",
  "timestamp": "2026-06-12T19:00:00Z",
  "session_id": "example-1",
  "event_id": "request-42",
  "model": "qwen-coder",
  "usage": {
    "input_tokens": 1200,
    "cached_input_tokens": 600,
    "output_tokens": 140
  },
  "tools": ["read_file", "edit"],
  "turns": 1
}
```

This record contributes one coding session, two tool calls and 1,340 tokens, of which 600 were cache reads. Use **per-event** usage. Repeated identical `event_id` values in the same session and source count once. Rows with the same `session_id` share a session. Give each child run its own session ID and set `kind` to `agent`. Send `turns: 0` if a record only adds usage to a turn already counted.

The source labels are [allowlisted](../yearbook/book.py). Besides the native readers, known names include `cursor`, `aider`, `continue`, `goose`, `windsurf`, `cline`, `roo`, `pi`, `antigravity`, `openrouter`, `openai`, `anthropic`, `local`, `ollama`, `llama.cpp`, `mlx` and `vllm`. Unknown names become “Other agents”. Use `kind: "coding"` or `kind: "chat"` consistently to override the default classification.

Try [the fictional example](../examples/usage.json).

```bash
python3 -m yearbook --year 2026 --no-discover --events examples/usage.json --open
```

## Saving and troubleshooting

- `--output` or `-o` sets a report path. `--json` also exports aggregate counts. Existing files are protected unless you pass `--force`.
- Use `--merge` for one or more independent aggregate exports. It disables automatic discovery. Supply the same year and zone used during generation. Use UTC across machines with different local zones. Combining two Git exports is rejected because the aggregate omits commit IDs.
- Use `--quiet` to hide progress, or `--help` for the complete list of options.
- Large histories can take time to decompress. Narrow the source list during setup. A source absent from a chapter may have no events in the chosen year or lack that metric.
- Retain your original histories. The HTML and JSON cannot reconstruct them.
