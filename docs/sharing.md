# Share a yearbook

Open the local report and choose **Share → Video & interactive link**. Preview each chapter, or play the whole story with its original instrumental. Keyboard users can tab to the player controls, adjust the position with the arrow keys and jump to chapters. Sound starts only when you press play or export.

## Save the whole film

**Download full video** always starts at the beginning, even when the preview is paused in the middle. Leave the tab visible until the file is ready. Each chapter runs for four seconds. A full ten-chapter yearbook is 40 seconds at 1080 × 1350. The animation uses the yearbook’s own art, fonts and music. Mute before exporting for a silent film.

The browser records the canvas and synthesized sound locally. It never requests a microphone or screen capture. Compatible browsers save MP4. Others may offer WebM or only the interactive link and PNGs. Rendering takes place in real time, so a busy device can drop frames. Hiding the tab or closing the window interrupts recording. A stopped export doesn’t save a partial video.

## Share an interactive link

- **Copy interactive link** creates a self-contained link on your device. The URL path holds a compact, readable-by-software summary. There is no upload on copy. Opening the URL sends the path to the hosting service. CloudFront replaces it with a common page path before the Lambda origin. The viewer’s browser rebuilds the animation.
- **Preview online & make a short link** opens that summary on [Agent Yearbook](https://yearbook.hammantlabs.com/). Choose **Create short link** there to store the encoded summary in the lookup table. Recreating the same link returns the same shortcut. If the shortener is unavailable, use the original interactive link.
- Share the video file and a clickable link together for social feeds. A video file on its own cannot contain clickable web controls. The online version includes chapter selection, replay, total counts and instructions to make another yearbook.

**Both link types are public to anyone who has them.** Copies may persist in browser history, messages, caches or platform previews. There is no sign-in, expiration or self-service revocation. Anyone can generate an example. The figures are self-reported and unverified. A short URL is a convenience, not a password.

## What travels

The link carries the year, demo flag, main and coding sessions, subagent runs, turns, calls, token and cache totals, fixed tool names and counts, monthly activity, changes in the leading tool, peak hour and starts, active-day and streak totals including the AI and Git day counts where available, Git commits, repository count, code additions and removals. A short link stores only its lookup key and the same packed numbers. The browser shows a subset on the film.

Daily history, the full hourly chart, project names, paths, prompts, email addresses, code, raw model names and IDs stay out of the link. Keep the original HTML and JSON private. They contain more detail. Use the PNG options for a narrower summary.
