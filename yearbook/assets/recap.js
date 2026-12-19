// Merge London, UTC or other local calendar labels before calculating streaks.
function activityCalendar(raw) {
  const days = { ...raw.total.days };
  const git = raw.git?.days || {};
  const agentDays = Object.keys(days).length;
  const gitDays = Object.keys(git).length;
  for (const [day, count] of Object.entries(git))
    days[day] = (days[day] || 0) + count;
  const dates = Object.keys(days).sort();
  let streak = 0,
    current = 0,
    before,
    streakEnd;
  for (const date of dates) {
    const day = Date.parse(date);
    current = day - before === 86400000 ? current + 1 : 1;
    if (current > streak) {
      streak = current;
      streakEnd = day;
    }
    before = day;
  }
  return { days, dates, agentDays, gitDays, streak, streakEnd };
}

// A deliberately small public model. Nothing here needs a path, a date, or a raw identifier.
function recapOf(raw) {
  const t = raw.total;
  const leaders = [];
  for (let m = 0; m < 12; m++) {
    const ranked = raw.sources
      .slice()
      .sort((a, b) => b.months[m] - a.months[m]);
    const leader = ranked[0];
    if (leader?.months[m] && leader.months[m] !== ranked[1]?.months[m])
      leaders.push([m, raw.sources.indexOf(leader), leader.months[m]]);
  }
  const { dates, streak, gitDays, agentDays } = activityCalendar(raw);
  const peakStarts = Math.max(...t.hours);
  return {
    year: raw.year,
    demo: raw.demo,
    sessions: t.sessions,
    coding: t.coding,
    agents: t.agents,
    tools: t.tools,
    tokens: t.tokens,
    cached: t.cached,
    turns: t.turns,
    days: dates.length,
    streak,
    ...(gitDays ? { agentDays, gitDays } : {}),
    months: t.months,
    peak: t.hours.indexOf(peakStarts),
    starts: peakStarts,
    tied: t.hours.filter((x) => x === peakStarts).length > 1,
    sources: raw.sources.map((s) => [s.name, s.sessions, s.tokens]),
    leads:
      leaders.length > 1 && leaders[0][1] !== leaders.at(-1)[1]
        ? [leaders[0], leaders.at(-1)]
        : [],
    commits: raw.git?.commits || 0,
    repos: raw.git?.repositories || 0,
    added: raw.git?.added || 0,
    removed: raw.git?.removed || 0,
  };
}

// The order here is the wire format. Append new names, never reorder them.
const sharedTools = [
  "Claude Code",
  "Codex",
  "Kimi Code",
  "OpenCode",
  "LM Studio",
  "Gemini CLI",
  "Copilot CLI",
  "ChatGPT",
  "Claude",
  "Ollama",
  "OpenAI API",
  "Anthropic API",
  "Local models",
  "Other agents",
  "Cursor",
  "OpenClaw",
  "Open WebUI",
  "Windsurf",
  "Cline",
  "Roo Code",
  "Pi",
  "Antigravity",
  "llama.cpp",
  "MLX",
  "OpenRouter",
  "vLLM",
  "Aider",
  "Continue",
  "Goose",
  "Claude Cowork",
];
const shareKeys =
  "year sessions coding agents tools tokens cached turns days streak peak starts commits repos added removed".split(
    " ",
  );
const yearbookSite = "https://yearbook.hammantlabs.com/";
function packRecap(d) {
  const values = [
    +d.demo,
    +d.tied,
    ...shareKeys.map((k) => d[k]),
    ...d.months,
    d.leads.length,
    ...d.leads.flat(),
    // Earlier codes have only tool triples here, so a pair is unambiguous.
    ...(d.gitDays ? [d.agentDays, d.gitDays] : []),
    ...d.sources.flatMap(([name, runs, tokens]) => [
      sharedTools.indexOf(name),
      runs,
      tokens,
    ]),
  ];
  if (values.some((x) => !Number.isSafeInteger(x) || x < 0))
    throw Error("Unsupported value");
  const bytes = [];
  for (let value of values) {
    while (value >= 128) {
      bytes.push(128 + (value % 128));
      value = Math.floor(value / 128);
    }
    bytes.push(value);
  }
  // A short checksum detects truncation by messaging apps. It is not a signature.
  const check = bytes.reduce((total, x) => (total * 31 + x) % 65521, 1);
  bytes.push(check >> 8, check & 255);
  return (
    "Y1" +
    btoa(String.fromCharCode(...bytes))
      .replaceAll("+", "-")
      .replaceAll("/", "_")
      .replaceAll("=", "")
  );
}
function unpackRecap(code) {
  const check = (ok) => {
    if (!ok) throw Error("This link is incomplete or from a newer yearbook.");
  };
  check(typeof code === "string" && /^Y1[a-zA-Z0-9_-]{8,1200}$/.test(code));
  const raw = atob(code.slice(2).replaceAll("-", "+").replaceAll("_", "/"));
  const values = [];
  let sumValue = 0,
    mult = 1;
  for (let i = 0; i < raw.length - 2; i++) {
    const x = raw.charCodeAt(i);
    sumValue += mult * (x % 128);
    if (x >= 128) {
      mult *= 128;
      check(mult <= 2 ** 49);
    } else {
      values.push(sumValue);
      sumValue = 0;
      mult = 1;
    }
  }
  check(values.every(Number.isSafeInteger));
  function take(max = Number.MAX_SAFE_INTEGER) {
    const value = values.shift();
    check(value <= max);
    return value;
  }
  const d = { demo: !!take(1), tied: !!take(1) };
  for (const k of shareKeys) d[k] = take();
  check(
    d.year >= 1970 &&
      d.year < 9999 &&
      d.streak <= d.days &&
      d.days <= 366 &&
      d.peak < 24,
  );
  check(
    d.starts <= d.sessions &&
      d.coding <= d.sessions &&
      d.cached <= d.tokens &&
      d.repos <= d.commits,
  );
  d.months = Array.from({ length: 12 }, () => take(d.sessions));
  const sum = (a) => a.reduce((x, y) => x + y, 0);
  check(sum(d.months) === d.sessions);
  const size = take(2);
  check(size !== 1);
  d.leads = Array.from({ length: size }, () => [
    take(11),
    take(sharedTools.length - 1),
    take(d.sessions),
  ]);
  if (values.length % 3 === 2) {
    d.agentDays = take(d.days);
    d.gitDays = take(Math.min(d.days, d.commits));
    check(d.gitDays > 0 && d.agentDays + d.gitDays >= d.days);
  }
  check(values.length % 3 === 0 && values.length <= 3 * sharedTools.length);
  d.sources = [];
  while (values.length)
    d.sources.push([
      sharedTools[take(sharedTools.length - 1)],
      take(d.sessions),
      take(d.tokens),
    ]);
  check(d.sources.every((s, i) => !i || d.sources[i - 1][1] >= s[1]));
  check(new Set(d.sources.map((s) => s[0])).size === d.sources.length);
  check(
    d.leads.every(
      ([m, i, v]) =>
        d.sources[i] && v > 0 && v <= d.sources[i][1] && v <= d.months[m],
    ),
  );
  check(
    sum(d.sources.map((s) => s[1])) === d.sessions &&
      sum(d.sources.map((s) => s[2])) === d.tokens,
  );
  check((d.sessions || d.agents || d.commits) && packRecap(d) === code);
  return d;
}
function recapLink(d) {
  const payload = packRecap(d);
  unpackRecap(payload);
  return yearbookSite + payload;
}
