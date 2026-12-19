# Privacy and security

Agent Yearbook reads local data. The CLI uses the Python standard library and, when requested or needed, local Git and Zstandard executables. Package managers can make network requests during installation. There is no analytics client, model API or background daemon.

## Data choices

- The default scan selects known session locations. Git, additional directories, API logs and chat exports require explicit arguments.
- Logs can contain secrets and private text. Parsing happens in memory. Nothing sends a prompt elsewhere for categorization. The report keeps fixed source labels, model families, tool categories and aggregate numbers. It gives no raw sample of a record that fails to parse.
- Git is for trusted working trees only. Read operations disable external diffs, text conversion, hooks and protocol access for the invoked processes. Only line and commit totals and recognized language names enter the output.
- An HTML or JSON report can still reveal routines, activity dates and usage levels. Keep it private. Generated files are private to the current user on systems with standard Unix permissions. Check the destination if you use a synced folder.
- **Share** makes a local video, PNG, summary or interactive URL. Public URLs can reveal your totals, tools, monthly patterns, peak hour and Git counts. A copied URL is generated offline. The hosting service receives the path when you open it. The optional shortener stores the summary in DynamoDB. No link type requires sign-in to view. See [sharing details](docs/sharing.md).
- The browser records only the animated canvas and optional synthesized soundtrack. Neither microphone nor system-audio access is needed.
- The report uses embedded fonts and artwork and a restrictive Content Security Policy. Opening an external link is an explicit navigation. Treat HTML obtained from other people like any other program.
- Only use archives, repositories and aggregate files you trust. Format limits reduce some accidental resource use. They do not make opening arbitrary data risk-free.

## Reporting problems

Use [private vulnerability reporting](https://github.com/jhammant/agent-yearbook/security/advisories/new) for sensitive issues. For parser bugs, describe the tool version and provide a minimal invented record. Never attach real session files, database dumps, exported conversations or account information.
