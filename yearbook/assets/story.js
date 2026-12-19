"use strict";
const $ = (id) => document.getElementById(id);
const report = JSON.parse($("report").textContent);
const { total: t, sources, year, git, demo } = report;
const num = (n) => n.toLocaleString("en-US");
const short = (n) =>
  n < 10000
    ? num(n)
    : n.toLocaleString("en-US", {
        notation: "compact",
        maximumFractionDigits: 2,
      });
const percent = (n, d) =>
  n && n / d < 0.005
    ? "<1%"
    : n < d && n / d > 0.995
      ? ">99%"
      : Math.round((n * 100) / (d || 1)) + "%";
const plural = (n, s, more = s + "s") => `${num(n)} ${n === 1 ? s : more}`;
const hourName = (i) => (i % 12 || 12) + (i < 12 ? " am" : " pm");
const monthNames =
  "January February March April May June July August September October November December".split(
    " ",
  );
const {
  days: calendarDays,
  dates: dayKeys,
  streak,
  streakEnd,
  agentDays,
  gitDays,
} = activityCalendar(report);
const dayCount = dayKeys.length;
const most = (list) => list.indexOf(Math.max(...list));
const peak = most(t.hours),
  month = most(t.months);
const sorted = (data) => Object.entries(data).sort((a, b) => b[1] - a[1]);
const voice =
  peak < 5
    ? "Night owl"
    : peak < 9
      ? "Early bird"
      : peak < 12
        ? "Morning maker"
        : peak < 17
          ? "Day shifter"
          : peak < 21
            ? "Evening builder"
            : "Night owl";
const repo = yearbookRepo;
const install = makeCommand;
const slides = [];
const stat = (value, label) =>
  `<div class="stat">${value}<small>${label}</small></div>`;
const stats = (...pairs) =>
  `<div class="statsGroup">${pairs.map((p) => stat(...p)).join("")}</div>`;
const lede = (text) => `<p class="lede">${text}</p>`;
const headline = (value, label) =>
  `<h2><span class="big${String(value).length >= 7 ? " long" : ""}">${value}</span><span class="label">${label}</span></h2>`;
const btn = (action, label, name = "", classes = "pill") =>
  `<button data-action="${action}" class="${classes}">${name ? icon(name) : ""}${label}</button>`;
const ext = (url, label) =>
  `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
const add = (name, color, left, right, layout = "") =>
  slides.push({ name, color, left, right, layout });
let index = 0,
  playing = false,
  timer = null,
  rankingMode = "sessions";
const dayName = (d) =>
  new Date(d).toLocaleDateString("en-GB", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });

function bars(rows, colors = [blue, coral, lemon, pink, cream]) {
  const top = rows[0]?.[1] || 1;
  return rows
    .slice(0, 5)
    .map(
      ([name, value], i) => `
    <div class="rank"><div class="split"><span>${name}</span><span class="rankNum" aria-label="${num(value)}">${short(value)}</span></div>
    <div class="track"><span style="width:${(value / top) * 100}%;background:${colors[i]}"></span></div></div>`,
    )
    .join("");
}

function leaderboard() {
  const ranking = sources
    .map((s) => [s.name, s[rankingMode]])
    .filter((r) => r[1])
    .sort((a, b) => b[1] - a[1]);
  const switcher =
    t.sessions && t.tokens
      ? `<div class="switch" role="group" aria-label="Rank tools by">
    ${["sessions", "tokens"].map((k) => `<button data-action="${k}" aria-pressed="${rankingMode === k}">${k === "sessions" ? "Sessions" : "Tokens"}</button>`).join("")}
  </div>`
      : "";
  return `<div class="ranking">${switcher}${bars(ranking)}</div>`;
}
function leaderTitle() {
  const ordered = sources
    .slice()
    .sort((a, b) => b[rankingMode] - a[rankingMode]);
  const lead = ordered[0];
  if (lead[rankingMode] === ordered[1]?.[rankingMode]) {
    return (
      "<h2>A tie at<br>the top.</h2>" +
      lede(
        `${lead.name} and ${ordered[1].name} each logged ${num(lead[rankingMode])} ${rankingMode}.`,
      ) +
      '<button class="under minor" data-action="stats">See all sources</button>'
    );
  }
  return (
    `<h2>${lead.name}<br>took the lead.</h2>` +
    lede(
      `It accounted for ${percent(lead[rankingMode], t[rankingMode])} of your ${rankingMode === "sessions" ? "sessions" : "recorded tokens"} across ${plural(sources.length, "tool")}.`,
    ) +
    `<button class="under minor" data-action="stats">See all sources</button>`
  );
}

const intro = t.sessions
  ? `${plural(t.sessions, "session")}. ${plural(sources.length, "AI tool")}.<br>Here’s how you built in ${year}.`
  : `A look back at ${t.agents ? plural(t.agents, "subagent run") : plural(git?.commits || 0, "commit")} in ${year}.`;
add(
  "Cover",
  lavender,
  `<h1>Your year<br>in agents.</h1>${lede(intro)}
  <div class="ctaRow">${btn("start", "Play my year", "play")}${demo ? btn("install", "Make yours", "", "under") : btn("video", "Video & link", "", "under")}</div>`,
  crew(year),
  "cover",
);

if (t.sessions) {
  const coding = t.coding === t.sessions ? "coding sessions" : "sessions";
  const peakText =
    t.sessions === 1
      ? `Your session started in ${monthNames[month]}.`
      : `${monthNames[month]} was ${t.months.filter((v) => v === t.months[month]).length > 1 ? "one of your busiest months" : "your busiest month"}, with ${plural(t.months[month], "session start")}.`;
  const labels = [];
  if (t.coding && t.coding < t.sessions)
    labels.push([num(t.coding), "in coding tools"]);
  if (t.turns) labels.push([short(t.turns), "recorded turns"]);
  if (t.projects && labels.length < 2)
    labels.push([num(t.projects), "workspaces"]);
  add(
    "Sessions",
    mint,
    headline(num(t.sessions), t.sessions === 1 ? coding.slice(0, -1) : coding) +
      lede(peakText) +
      (labels.length ? stats(...labels) : ""),
    monthChart(t.months),
  );
}
if (sources.length > 1 && (t.sessions || t.tokens)) {
  rankingMode = t.sessions ? "sessions" : "tokens";
  add("The lineup", "#ffadcd", leaderTitle, leaderboard);
}
if (sources.length > 1 && t.months.filter((n) => n).length >= 2) {
  const leaders = t.months
    .map((n, i) => {
      if (!n) return null;
      const top = sources.slice().sort((a, b) => b.months[i] - a.months[i]);
      return top[0].months[i] === top[1].months[i]
        ? null
        : { name: top[0].name, m: i, count: top[0].months[i] };
    })
    .filter(Boolean);
  const first = leaders[0],
    last = leaders.at(-1);
  if (first && last && first.name !== last.name) {
    add(
      "Changing tools",
      "#f9d2a7",
      `<h2>A change<br>in the lead.</h2>` +
        lede(
          `${first.name} led in ${monthNames[first.m]} with ${plural(first.count, "session")}. In ${monthNames[last.m]}, ${last.name} was first with ${num(last.count)}.`,
        ) +
        '<p class="minor">Based on the months with a clear leader in your saved history.</p>',
      monthlyMix(sources, t.months),
    );
  }
}
if (t.tokens) {
  const lead = sorted(t.models)[0];
  const who =
    lead && !["Unlabelled", "Other models"].includes(lead[0])
      ? `${lead[0]} accounted for ${percent(lead[1], t.tokens)}. `
      : "";
  const hit = t.cached
    ? `${short(t.cached)} tokens came from cache reads.`
    : "Only reported usage is included.";
  add(
    "Tokens",
    "#ffcf76",
    headline(short(t.tokens), "recorded tokens") +
      lede(who + hit) +
      (t.input || t.output
        ? stats(
            [short(t.input), "input incl. cache"],
            [short(t.output), "output"],
          )
        : "") +
      `<button class="under minor" data-action="stats">How tokens are counted</button>`,
    vinyl(t),
  );
}
if (t.agents || t.tools) {
  const calls = t.tools
    ? `Your tools logged ${plural(t.tools, "call")}. ${sorted(t.toolKinds)[0][0]} led with ${short(sorted(t.toolKinds)[0][1])}.`
    : "Each one has its own recorded thread alongside your main sessions.";
  const text = t.agents
    ? headline(
        num(t.agents),
        t.agents === 1 ? "subagent run" : "subagent runs",
      ) + lede(calls)
    : headline(short(t.tools), t.tools === 1 ? "tool call" : "tool calls") +
      lede(
        `${sorted(t.toolKinds)[0][0]} topped the list, accounting for ${percent(sorted(t.toolKinds)[0][1], t.tools)} of calls.`,
      );
  add(
    "Behind the scenes",
    "#a7c4ff",
    text,
    t.tools
      ? `<div class="ranking">${bars(sorted(t.toolKinds), [cream, lemon, coral, pink, blue])}</div>`
      : singleBot("joy", cream, lemon),
  );
}
if (dayCount) {
  const streakText =
    streak > 1
      ? `Your longest streak ran for ${streak} straight days, from ${dayName(streakEnd - (streak - 1) * 86400000)} to ${dayName(streakEnd)}.`
      : `Activity shows up on ${dayCount === 1 ? dayName(streakEnd) : "the coloured dates"}.`;
  add(
    "Your calendar",
    lemon,
    headline(num(dayCount), dayCount === 1 ? "active day" : "active days") +
      lede(streakText) +
      (gitDays
        ? `<p class="minor">${num(agentDays)} days with AI · ${num(gitDays)} with Git · ${num(agentDays + gitDays - dayCount)} with both. Includes automated runs and manual commits.</p>`
        : `<p class="minor">Darker squares mean more recorded activity, including automated runs.</p>`),
    wallCalendar(calendarDays, year),
  );
}
if (Math.max(...t.hours)) {
  const tied = t.hours.filter((v) => v === t.hours[peak]).length > 1;
  add(
    "Your rhythm",
    "#ffab85",
    `<h2>${tied ? "A tie at<br>the top." : voice + "."}</h2>` +
      lede(
        `${hourName(peak)} was ${tied ? "one of your busiest hours" : "your busiest hour"} for starting sessions. ${plural(t.hours[peak], "session")} began between ${hourName(peak)} and ${hourName((peak + 1) % 24)}.`,
      ) +
      `<p class="minor">${report.zone}. Session starts include automated runs.</p>`,
    clockArt(t.hours, peak),
  );
}
if (git?.commits) {
  add(
    "Git",
    mint,
    headline(
      num(git.commits),
      git.commits === 1 ? "Git commit" : "Git commits",
    ) +
      lede(
        Object.keys(git.languages).length
          ? `Across ${plural(git.repositories, "repository", "repositories")}, your commits touched ${plural(Object.keys(git.languages).length, "language")}.`
          : `Your Git history spans ${plural(git.repositories, "repository", "repositories")}. No matching code file extensions were found.`,
      ) +
      `<p class="minor">Code additions and removals from matching Git authors. AI authorship is unknown.</p>`,
    codeDiff(git),
  );
}
add(
  "The yearbook",
  lavender,
  `<h2>That’s your<br>${year}.</h2>` +
    lede(
      demo
        ? "Ready for your own recap? Run Agent Yearbook on your computer."
        : "Keep a copy of the highlights. Choose a video, an interactive link or a share card.",
    ) +
    `<div class="ctaRow">${demo ? btn("install", "Make yours", "right") : btn("video", "Video & link", "share")}
    ${btn("restart", "Replay", "replay", "under")}</div>`,
  '<canvas id="finalCard" width="1080" height="1350" role="img" aria-label="Year highlights"></canvas>',
  "final",
);

function pause() {
  clearTimeout(timer);
  playing = false;
  updatePlayer();
}
function start() {
  playing = true;
  updatePlayer();
  clearTimeout(timer);
  timer = setTimeout(() => go(index + 1, true), 9000);
}
function updatePlayer() {
  $("timeline").classList.toggle("playing", playing);
  $("player").innerHTML = icon(playing ? "pause" : "play", 23);
  $("player").setAttribute(
    "aria-label",
    playing ? "Pause story" : "Play story",
  );
  $("player").title = playing ? "Pause story" : "Play story";
}
function renderSlide() {
  const slide = slides[index];
  const html = (content) =>
    typeof content === "function" ? content() : content;
  document.documentElement.style.setProperty("--bg", slide.color);
  document.querySelector("meta[name=theme-color]").content = slide.color;
  $("stage").innerHTML =
    `<section class="slide ${slide.layout}" aria-label="${slide.name}">
     <div class="copy">${html(slide.left)}</div><div class="visual">${html(slide.right)}</div></section>`;
  if ($("finalCard")) drawCard($("finalCard"));
  $("position").innerHTML =
    `${String(index + 1).padStart(2, "0")} <span>/ ${String(slides.length).padStart(2, "0")}</span>`;
  Array.from($("timeline").children).forEach((button, i) => {
    button.className = i === index ? "current" : i < index ? "on" : "";
    if (i === index) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  });
  $("prev").disabled = index === 0;
  $("next").disabled = index === slides.length - 1;
  $("announce").textContent =
    `Chapter ${index + 1} of ${slides.length}. ${slide.name}. ${$("stage").querySelector(".copy").innerText}`;
}
function go(next, auto = false) {
  pause();
  if (next < 0 || next >= slides.length) return;
  $("stage").style.setProperty("--dir", next < index ? "-22px" : "22px");
  index = next;
  renderSlide();
  if (auto && index < slides.length - 1) start();
}
function toggle() {
  if (playing) pause();
  else if (index === 0 || index === slides.length - 1) go(1, true);
  else start();
}

$("timeline").innerHTML = slides
  .map(
    (slide, i) =>
      `<button title="${slide.name}" aria-label="Go to ${slide.name}" data-chapter="${i}"></button>`,
  )
  .join("");
$("demoFlag").hidden = !demo;
$("prev").innerHTML = icon("left", 25);
$("next").innerHTML = icon("right", 25);
$("stats").innerHTML = icon("stats", 19) + "<span>All stats</span>";
$("share").innerHTML = icon("share", 19) + "<span>Share</span>";
$("dismiss").innerHTML = icon("close", 21);
$("player").onclick = toggle;
$("prev").onclick = () => go(index - 1);
$("next").onclick = () => go(index + 1);
$("home").onclick = () => go(0);
$("stats").onclick = () => modal("stats");
$("share").onclick = () => modal("share");
$("dismiss").onclick = () => $("popup").close();
$("popup").addEventListener("click", (e) => {
  const b = $("popup").getBoundingClientRect();
  if (
    e.target === $("popup") &&
    (e.clientX < b.left ||
      e.clientX > b.right ||
      e.clientY < b.top ||
      e.clientY > b.bottom)
  )
    $("popup").close();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) pause();
});
document.addEventListener("keydown", (e) => {
  if ($("popup").open || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === "ArrowRight") go(index + 1);
  else if (e.key === "ArrowLeft") go(index - 1);
  else if (e.key === "Home") go(0);
  else if (e.key === "End") go(slides.length - 1);
  else if (e.code === "Space" && e.target.tagName !== "BUTTON") toggle();
  else return;
  e.preventDefault();
});
let finger;
$("stage").addEventListener(
  "touchstart",
  (e) => {
    finger = e.touches.length === 1 ? e.touches[0] : null;
  },
  { passive: true },
);
$("stage").addEventListener(
  "touchend",
  (e) => {
    if (!finger) return;
    const dx = e.changedTouches[0].clientX - finger.clientX;
    const dy = e.changedTouches[0].clientY - finger.clientY;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.6)
      go(index - Math.sign(dx));
    finger = null;
  },
  { passive: true },
);
$("stage").addEventListener("touchcancel", () => {
  finger = null;
});

function table(headers, rows, foot = []) {
  const cells = (items, head = false) =>
    `<tr>${items
      .map((value, i) => {
        const tag = head || !i ? "th" : "td";
        return `<${tag}${tag === "th" ? ` scope="${head ? "col" : "row"}"` : ""}>${value}</${tag}>`;
      })
      .join("")}</tr>`;
  return `<div class="scroller" tabindex="0"><table><thead>${cells(headers, true)}</thead>
      <tbody>${rows.map((row) => cells(row)).join("")}</tbody>${foot.length ? `<tfoot>${cells(foot)}</tfoot>` : ""}</table></div>`;
}
function details(title, content, expanded = false) {
  return `<details ${expanded ? "open" : ""}><summary>${title}</summary>${content}</details>`;
}
const measured = (s, k) => (s.metered ? num(s[k]) : "—");
function overview() {
  const row = (s) => [
    s.name || "Total",
    num(s.sessions),
    num(s.agents),
    num(s.turns),
    num(s.tools),
    measured(s, "tokens"),
    `${num(s.metered)} / ${num(s.sessions + s.agents)}`,
  ];
  const usageRow = (s) => [
    s.name || "Total",
    measured(s, "input"),
    measured(s, "cached"),
    measured(s, "output"),
    measured(s, "tokens"),
  ];
  const missing = Object.entries(report.warnings).map(
    ([label, count]) => `${label} (${num(count)})`,
  );
  const coverage = Object.entries(report.files).map(([key, count]) => [
    key,
    num(count),
  ]);
  const months = t.months.map((n, i) => [monthNames[i], num(n)]);
  const activity = dayCount
    ? `<p>${dayName(dayKeys[0])} – ${dayName(dayKeys[dayCount - 1])}, ${year}. ${num(dayCount)} active days in ${report.zone}.${gitDays ? ` ${agentDays} with AI activity, ${gitDays} with Git commits, ${agentDays + gitDays - dayCount} with both. Each date counts once.` : ""}</p>`
    : "";
  return `${demo ? "<p><b>Demo data.</b> This fictional year shows what a report can look like.</p>" : ""}
    ${activity}
    ${report.merged > 1 ? "<p>Combined from " + num(report.merged) + " sets of counts. Histories on different devices may overlap.</p>" : ""}
    ${missing.length ? `<div class="warning">${missing.join("<br>")}</div>` : ""}
    ${
      sources.length
        ? `<h3>Sessions and subagents</h3>
    ${table(["Source", "Sessions", "Subagents", "Turns", "Tool calls", "Tokens", "Metered runs"], sources.map(row), row(t))}
    <p>${num(t.coding)} sessions in coding tools and ${num(t.sessions - t.coding)} other sessions. Counts include automated activity. Each distinct main thread counts once. Child threads are separate.</p>
    <p>Metered runs include main sessions and subagents with recorded tokens. A dash means usage wasn’t available. Tool calls and turns count observed events only.</p>`
        : ""
    }
    ${
      t.tokens
        ? details(
            "Token breakdown",
            table(
              ["Source", "Input", "Of which cached", "Output", "Total"],
              sources.map(usageRow),
              usageRow(t),
            ) +
              "<p>Input includes cache reads and writes where reported. Reasoning is part of output when supplied. Some tools report only a total. These are usage figures, not a bill.</p>" +
              table(
                ["Model family", "Recorded tokens"],
                sorted(t.models).map(([k, v]) => [k, num(v)]),
              ) +
              "<p>Model IDs are grouped into familiar families. Unlabelled usage has no model ID.</p>",
            true,
          )
        : ""
    }
    ${
      git
        ? details(
            "Git activity",
            `<p>${plural(git.commits, "commit")} from matching authors. ${plural(git.scanned, "working tree")} scanned. Duplicate commits and merge commits are excluded.</p>
      <p>Code files had ${num(git.added)} added and ${num(git.removed)} removed lines. All text files combined had ${num(git.textAdded)} added and ${num(git.textRemoved)} removed lines. Changes include human and AI-assisted work.</p>` +
              table(
                ["Language", "Added + removed"],
                sorted(git.languages).map(([k, v]) => [k, num(v)]),
              ),
          )
        : ""
    }
    ${
      t.tools
        ? details(
            "Tool calls",
            table(
              ["Category", "Calls"],
              sorted(t.toolKinds).map(([k, v]) => [k, num(v)]),
            ),
          )
        : ""
    }
    ${
      t.sessions
        ? details(
            "Sessions by month",
            table(["Month", "Starts"], months) +
              `<p>Each session is assigned to its first recorded event in ${year}. ${num(t.projects)} source-specific workspace identifiers were seen. Temporary folders count separately.</p>`,
          )
        : ""
    }
    ${coverage.length ? details("Files read", table(["Reader", "Files"], coverage) + "<p>Only retained local history and supplied imports can appear. A file may contain many sessions or none for this year.</p>") : ""}
    <div class="ctaRow">${btn("data", "Save aggregate JSON", "download", "border")}${demo ? btn("install", "Make yours", "right") : ""}</div>
    <p class="foot">Your report contains aggregate activity, including dates. Share the card to leave daily activity out. ${ext(repo, "View source")}</p>`;
}

function highlights() {
  const pairs = [];
  if (t.sessions) pairs.push([t.sessions, "Sessions"]);
  if (t.agents) pairs.push([t.agents, "Subagents"]);
  if (t.tokens)
    pairs.push([
      t.tokens,
      t.cached
        ? "Tokens (" + percent(t.cached, t.tokens) + " cached)"
        : "Recorded tokens",
    ]);
  if (git?.commits) pairs.push([git.commits, "Commits"]);
  if (git?.added) pairs.push([git.added, "Code lines added"]);
  if (t.tools) pairs.push([t.tools, "Tool calls"]);
  if (dayCount) pairs.push([dayCount, "Active days"]);
  if (streak > 1) pairs.push([streak, "Day streak"]);
  if (t.turns) pairs.push([t.turns, "Recorded turns"]);
  if (sources.length) pairs.push([sources.length, "Tools"]);
  return pairs.slice(0, 6);
}

let cardStyle = "highlights";
const topTools = sources.filter((s) => s.sessions > 0).slice(0, 5);
function cardText() {
  if (cardStyle === "lineup") {
    return [
      `My ${year} AI tools${demo ? " (demo)" : ""}`,
      ...topTools.map((s) => `${s.name}  ${plural(s.sessions, "session")}`),
      repo,
    ].join("\n");
  }
  return [
    `My ${year} in agents${demo ? " (demo)" : ""}`,
    ...highlights().map(([n, k]) => `${k}  ${num(n)}`),
    ...(git?.commits
      ? ["Git includes manual edits. Sessions may be automated."]
      : []),
    repo,
  ].join("\n");
}

async function drawCard(canvas, style = "highlights") {
  const lineup = style === "lineup";
  await Promise.all([
    document.fonts.load("800 98px Display"),
    document.fonts.load("700 40px Body"),
  ]);
  const ctx = canvas.getContext("2d");
  const rect = (x, y, w, h, color, r = 0) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.fill();
  };
  function text(
    str,
    x,
    y,
    max,
    size,
    weight = 800,
    font = "Display",
    color = ink,
  ) {
    ctx.fillStyle = color;
    ctx.font = `${weight} ${size}px ${font},sans-serif`;
    ctx.textAlign = "left";
    ctx.fillText(str, x, y, max);
  }
  rect(0, 0, 1080, 1350, lineup ? mint : lavender);
  text("Agent Yearbook", 63, 91, 620, 50);
  text(
    demo ? "Demo edition" : String(year),
    demo ? 761 : 910,
    86,
    255,
    39,
    700,
    "Body",
  );
  rect(62, 121, 956, 4, ink);
  const hero = singleBot(
    lineup ? "heart" : "happy",
    lineup ? blue : cream,
    lineup ? pink : lemon,
  ).replace('class="drawing"', 'width="1020" height="860"');
  const img = new Image();
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(hero);
  text("My " + year, 57, 336, 505, 139);
  text(lineup ? "AI tools." : "in agents.", 56, 465, 528, 132);
  try {
    await img.decode();
    ctx.drawImage(img, 556, 146, 505, 426);
  } catch {
    text(">_", 714, 427, 268, 196);
  }
  const list = highlights();
  rect(61, 576, 969, 634, ink, 38);
  rect(52, 564, 965, 630, ink, 38);
  rect(57, 569, 955, 620, cream, 33);
  if (lineup) {
    const step = 550 / topTools.length;
    topTools.forEach((s, i) => {
      const base = 595 + i * step + step / 2;
      const bar = (815 * s.sessions) / topTools[0].sessions;
      text(s.name, 110, base, 565, 53);
      const value = num(s.sessions);
      ctx.textAlign = "right";
      ctx.fillText(value, 932, base, 240);
      rect(
        110,
        base + 18,
        Math.max(12, bar),
        23,
        [blue, coral, "#8570c9", "#f060a7", "#449672"][i],
        9,
      );
    });
  } else {
    const cols = list.length > 1 ? 2 : 1;
    const rows = Math.ceil(list.length / cols);
    const dy = 576 / rows;
    list.forEach(([value, label], i) => {
      const x = 103 + (i % cols) * 468;
      const baseline = 581 + Math.floor(i / cols) * dy + dy / 2;
      text(
        value < 1000000 ? num(value) : short(value),
        x,
        baseline + 14,
        423,
        95,
      );
      text(label, x, baseline + 66, 425, 35, 700, "Body");
    });
  }
  text(
    lineup
      ? `${plural(t.sessions, "session")} across ${plural(sources.length, "tool")}.`
      : git?.commits
        ? "Git includes manual edits. Sessions may be automated."
        : "Based on recorded activity.",
    66,
    1255,
    941,
    31,
    600,
    "Body",
  );
  text("github.com/jhammant/agent-yearbook", 66, 1310, 930, 32, 750, "Body");
}

let ready, activeMovie;
function stopMovie() {
  activeMovie?.dispose();
  activeMovie = null;
}
$("popup").addEventListener("close", stopMovie);
function modal(type) {
  pause();
  stopMovie();
  const box = $("popup");
  box.classList.toggle("compact", type === "install");
  $("modalTitle").textContent = {
    stats: `${year} in numbers`,
    share: "Share your year",
    video: "Video & interactive link",
    install: "Make your yearbook",
  }[type];
  if (type === "stats") $("contents").innerHTML = overview();
  if (type === "video") {
    const d = recapOf(report);
    $("contents").innerHTML =
      movieMarkup(d) +
      '<div class="alternatives">' +
      btn("share", "Share a PNG or text", "", "under") +
      '<a target="_blank" rel="noreferrer noopener" href="' +
      recapLink(d) +
      '#shorten">Preview online &amp; make a short link ↗</a></div>';
    activeMovie = mountMovie($("contents"), d);
  }
  if (type === "share") {
    cardStyle = "highlights";
    $("contents").innerHTML = `<div class="shareLayout">
      <canvas id="preview" width="1080" height="1350" aria-label="Share card" role="img"></canvas>
      <div>${topTools.length ? '<div class="switch" role="group" aria-label="Card style"><button data-action="highlights" aria-pressed="true">Highlights</button><button data-action="lineup" aria-pressed="false">AI tools</button></div>' : "<h3>Just the highlights.</h3>"}
      <p>${demo ? "This preview uses fictional data. " : ""}The card leaves out prompts, file paths, project names and daily activity.</p>
      <div class="filmChoice">${btn("video", "Video & interactive link", "play", "pill")}<p>Play or download all ${filmChapters(recapOf(report)).length} chapters, or share an interactive version.</p></div>
      <div class="ctaRow">${btn("png", "Download PNG", "download")}${btn("copy", "Copy summary", "copy", "border")}</div>
      <div id="toast" role="status"></div></div></div>`;
    ready = drawCard($("preview"));
  }
  if (type === "install") {
    $("contents").innerHTML =
      `<p>Run this in your terminal with ${ext("https://docs.astral.sh/uv/", "uv")} and Git installed. It downloads Agent Yearbook, reads supported local histories and opens a private HTML file.</p>
      <pre id="cmd">${install}</pre>
      <div class="ctaRow">${btn("command", "Copy command", "copy")}${ext(repo, "See the source")}</div>
      <div id="toast" role="status"></div>
      <p>Add <code>--git ~/dev</code> for code changes in trusted repositories. Use <code>--chat export.zip</code> for a ChatGPT or Claude export.</p>
      <p class="foot">No sign-in, telemetry or uploads. The report works offline.</p>`;
  }
  if (!box.open) box.showModal();
  box.scrollTop = 0;
  $("dismiss").focus({ preventScroll: true });
}

function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    if ($("toast")) $("toast").textContent = "Copied.";
  } catch {
    const field = document.createElement("textarea");
    field.value = text;
    field.readOnly = true;
    field.rows = 5;
    field.style.width = "100%";
    if (!$("toast")) return;
    $("toast").replaceChildren(field);
    field.focus();
    field.select();
    if (document.execCommand("copy")) $("toast").textContent = "Copied.";
  }
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.chapter !== undefined) {
    go(Number(b.dataset.chapter));
    return;
  }
  const action = b.dataset.action;
  if (action === "start" || action === "restart") go(1, true);
  if (["stats", "share", "install", "video"].includes(action)) modal(action);
  if (action === "sessions" || action === "tokens") {
    pause();
    rankingMode = action;
    $("stage").querySelector(".copy").innerHTML = leaderTitle();
    $("stage").querySelector(".visual").innerHTML = leaderboard();
    document
      .querySelector(`[data-action="${action}"]`)
      .focus({ preventScroll: true });
  }
  if (action === "highlights" || action === "lineup") {
    cardStyle = action;
    for (const button of $("contents").querySelectorAll(".switch button")) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.action === cardStyle),
      );
    }
    $("toast").textContent = "";
    ready = drawCard($("preview"), cardStyle);
  }
  if (action === "copy") await copy(cardText());
  if (action === "command") await copy(install);
  const name = `agent-yearbook-${demo ? "demo-" : ""}${year}`;
  if (action === "data")
    saveBlob(
      new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
      name + ".json",
    );
  if (action === "png") {
    const preview = $("preview");
    try {
      await ready;
      const blob = await new Promise((resolve) =>
        preview.toBlob(resolve, "image/png"),
      );
      if (!blob) throw new Error("Missing image");
      saveBlob(blob, name + (cardStyle === "lineup" ? "-tools" : "") + ".png");
      if ($("toast")) $("toast").textContent = "PNG ready for download.";
    } catch {
      if ($("toast"))
        $("toast").textContent =
          "Couldn’t save the image. Try copying the summary.";
    }
  }
});
renderSlide();
updatePlayer();
