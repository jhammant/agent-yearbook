# How Agent Yearbook counts

## Calendar and coverage

The selected year starts at midnight on January 1 and ends just before the next January 1. The default is the system local time zone. `--tz Europe/London` or `--tz UTC` makes the boundary explicit. Epoch seconds, epoch milliseconds and ISO timestamps are supported. A timestamp without a zone uses the selected zone.

A main thread counts once if at least one supported activity event falls in that year, including resumed threads. It contributes one start to the month and hour of its first observed event **within that year**. A thread that crosses New Year can appear in both reports. Setup-only files are ignored.

- **Coding sessions** are main threads from coding clients or custom events marked `coding`. This is a classification by source. Prompts are never sent to a classifier.
- **Subagents** count separately identified child threads, including children with no surviving parent. A request to launch a tool does not prove a child ran.
- **Turns** use recorded user turns, prompts or task-start events, depending on the reader. Chat exports follow the selected branch when it is available. Activity includes automated work.
- **Active days** count the union of dates with AI activity and, when enabled, dates with matching Git commits. A date with both counts once. The report, video and shared viewer show the split when commit dates are available. The streak uses the same union. Reports generated before 1.2 have no Git dates and keep their original AI-only calendar until rescanned. The heatmap shades relative event volume. A dark day need not mean many hours of work. The longest streak uses consecutive calendar dates.
- **Tool calls** count recorded invocations, including calls that later failed. A tool that bundles several operations can count as one call. Names are mapped to broad categories, such as edits or terminal commands.
- **Workspaces** count distinct observed directory or project identifiers within each source. A folder used in two tools counts in each. Temporary worktrees can make this figure much higher than your number of repositories.
- **Monthly leaders** use session starts. A change in the lead appears only when different tools lead the earliest and latest untied months. Missing history can affect the result.

### When transcripts have expired

Claude Code and Codex can retain timestamped prompt history longer than transcripts. Agent Yearbook reads transcripts first, then checks submitted inputs by session ID. Blank and slash-prefixed history entries are skipped. A missing thread can restore a session and turns. A retained thread can only gain missing activity dates from the fallback. A supplied Claude History MCP index comes next. The local Claude daily cache can mark a day with a positive message count using its original calendar label. It cannot restore sessions or tokens. None of these sources adds usage to an already counted response.

Pi uses the same message format as OpenClaw. Cowork is counted separately from coding sessions. An Aider Markdown chat contributes one session on its start date when it contains a prompt. Its Markdown does not supply exact token usage or per-turn timestamps.

Open **All stats** to see which sources contributed data. The app skips missing default locations. Malformed records, unreadable files, large unrecognized records and unsupported compression produce warnings. An empty year exits with status 1. There is no silent fallback to demo data.

## Tokens

Metered runs are the main threads and child runs with positive recorded token usage. A bar such as `6 / 10` means six runs had usage records. It tells you nothing about the size of the four unmetered runs. Missing counts stay missing.

| Reader | Accounting |
| --- | --- |
| Claude Code and Anthropic usage | Sum fresh input, cache writes, cache reads and output. For a streamed Claude response the largest reported usage snapshot wins. Repeated blocks and backup copies contribute usage once. Separate tool blocks can still contribute calls. |
| Codex | Prefer individual response usage records. For older logs use the positive changes between cumulative snapshots, starting a new segment after resets. Cache and reasoning details are already included in input and output. |
| Kimi Code | Sum input other, input cache read, input cache creation and output. Use explicit usage records when available, otherwise step usage or older status events. Context-window occupancy is excluded. |
| OpenCode | Count the newer message representation for migrated sessions and use legacy tables for other sessions. Include fresh input, cache reads and writes, output and separately reported reasoning. |
| LM Studio | Count the selected generation’s reported prompt and prediction tokens. Conversation creation time is used when there is no per-message time. Regenerations you discarded are outside this measure. |
| Gemini CLI | Use input, output, thoughts and reported totals. Cached input is a subset. |
| Ollama | Use the final response’s `prompt_eval_count` and `eval_count`. Streaming fragments are ignored. |
| Chat exports | Use actual usage metadata if present. There is no estimate based on message length. |

**Example.** A Claude response with 10 fresh input tokens, 40 cache-write tokens, 100 cache-read tokens and 7 output tokens contributes 157. An OpenAI response with 150 input tokens including 100 cached, and 7 output tokens including reasoning, also contributes 157.

The token chapter groups reported model identifiers into a fixed set of families. Unrecognized names become “Other models”. Missing names become “Unlabelled”. A total may exceed the sum of displayed input and output if some records only report a total.

Different models use different tokenizers. Reused context can dominate a recap. These figures measure recorded traffic. They cannot determine your bill, work hours, time saved or productivity.

See [Anthropic’s cache accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), [OpenAI’s reasoning token guide](https://developers.openai.com/api/docs/guides/reasoning) and [Ollama response fields](https://docs.ollama.com/api/chat).

## Git

`--git` is opt-in. A path can be one repository or a parent directory. The default search goes two directories deep, stops descending at a checkout and skips hidden folders, common build and dependency folders, and symlinks. Use `--depth 3` for nested collections, or pass multiple `--git` roots.

By default, the repo's effective `user.email` is matched against the original author email, case-insensitively. Each `--author` replaces the default lookup with the supplied list. Repeat the option for aliases. An exact name can match someone else with that name, so prefer email.

```bash
python3 -m yearbook --git ~/code --author dev@example.org --author 123+dev@users.noreply.github.com
```

The scan uses the commit timestamp for the selected year. It reads `HEAD` and local branches, skips merges and counts each matching commit hash once across all scanned worktrees. A repository contributes to the active count when it supplies a previously unseen commit. Shallow clones and unmerged remote-only branches can leave gaps. Cherry-picks with new hashes count separately.

Git supplies additions and removals via [NUL-delimited numstat records](https://git-scm.com/docs/git-diff). Binary records and common audio/video extensions are excluded. Detected renames use the destination name. Code counts use the [extension and directory filters](../yearbook/gitstats.py), excluding many vendor, build, generated and minified files. All-text counts include docs, lock files and data. A vendored or generated file in a normal source folder can still count. Language shares use lines added plus lines removed. Repeated edits count repeatedly.

Git and agent activity are independent records. A Git commit can include human and AI-assisted work, during or outside a session. No attempt is made to claim AI authorship from timestamp proximity.
