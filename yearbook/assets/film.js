// The browser preview and the exported film run on an identical beat clock.
// Each illustration is drawn from parts, so the timeline can seek to any frame.
function filmChapters(d) {
  return [
    "My year",
    d.sessions && "Sessions",
    d.sources.length > 1 && d.sessions && "My lineup",
    d.leads.length && "Changing tools",
    d.tokens && "Tokens",
    (d.agents || d.tools) && "Subagents & tools",
    d.days && "Activity",
    d.starts && "My rhythm",
    d.commits && "Git",
    "Highlights",
  ].filter(Boolean);
}

async function filmArtwork(load) {
  const sprites = {};
  const prepare = async (
    name,
    body,
    w = 320,
    h = 260,
    box = "-20 -15 320 260",
  ) => {
    const svg = drawing(body, box).replace(
      'class="drawing"',
      'width="' + w * 3 + '" height="' + h * 3 + '"',
    );
    sprites[name] = await load(svg);
  };
  await Promise.all([
    ...[
      ["happy", cream, "#aa90e9", lemon],
      ["heart", coral, "#b83b49", pink],
      ["wink", blue, "#3432ae", cream],
      ["joy", cream, "#aa90e9", lemon],
      ["code", blue, "#3432ae", cream],
      ["love", lemon, "#9dbd2a", pink],
    ].map(([name, c, s, l]) =>
      prepare(
        name,
        monitor(0, 0, 1, 0, c, s, name === "love" ? "heart" : name, l),
      ),
    ),
    prepare("keys", keyboard(50, 6, 1, 0), 320, 118, "0 0 320 118"),
  ]);
  return sprites;
}

function createFilm(ctx, d, art) {
  const list = filmChapters(d),
    W = 1080,
    H = 1350,
    mid = 540;
  const peach = "#ffb282",
    sun = "#ffce69",
    royal = "#4a38c8",
    sky = "#a7c7ff";
  const colors = {
    "My year": lavender,
    Sessions: mint,
    "My lineup": "#ffadca",
    "Changing tools": peach,
    Tokens: sun,
    "Subagents & tools": sky,
    Activity: lemon,
    "My rhythm": "#242046",
    Git: mint,
    Highlights: lavender,
  };
  const fmt = new Intl.NumberFormat("en-US");
  const tiny = new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 2,
  });
  const n = (x) => fmt.format(x),
    brief = (x) => (x < 1000000 ? n(x) : tiny.format(x));
  const months =
    "January February March April May June July August September October November December".split(
      " ",
    );
  const pluralize = (x, one, many = one + "s") =>
    n(x) + " " + (x === 1 ? one : many);
  const PI = Math.PI,
    TAU = 2 * PI,
    sin = Math.sin,
    cos = Math.cos;
  const unit = (x) => Math.min(1, Math.max(0, x)),
    out = (x) => 1 - (1 - unit(x)) ** 4;
  const smooth = (x) => unit(x) ** 2 * (3 - 2 * unit(x));
  const pop = (x) => 1 + 2.6 * (unit(x) - 1) ** 3 + 1.6 * (unit(x) - 1) ** 2;
  const track = d.sources.filter((r) => r[1]).slice(0, 5);
  const tokenLeader = d.sources.slice().sort((a, b) => b[2] - a[2])[0];
  let time = 0,
    b = 0,
    beat = 0,
    fg = ink;
  function pose(x, y, angle, scale, draw) {
    if (scale <= 0.0001) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate((angle * PI) / 180);
    ctx.scale(scale, scale);
    draw();
    ctx.restore();
  }
  function path(fill, stroke, width = 6) {
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = width;
      ctx.stroke();
    }
  }
  function box(x, y, w, h, r, fill, border = null, width = 6) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    path(fill, border, width);
  }
  function disk(x, y, r, fill, border = null, width = 6) {
    ctx.beginPath();
    ctx.arc(x, y, r, 0, TAU);
    path(fill, border, width);
  }
  function line(x, y, u, v, color, width = 6) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(u, v);
    path(null, color, width);
  }
  function label(
    s,
    x,
    y,
    size,
    max = 942,
    color = fg,
    kind = "Display",
    align = "center",
  ) {
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.textBaseline = "alphabetic";
    ctx.font =
      (kind === "Display" ? "800 " : "740 ") +
      size +
      "px " +
      kind +
      ",sans-serif";
    ctx.fillText(String(s), x, y, max);
  }
  function appear(s, y, size, delay = 0, max = 942, x = mid, color = fg) {
    const p = pop((b - delay) / 0.85);
    pose(x, y - size * 0.35, 0, p, () =>
      label(s, 0, size * 0.35, size, max, color),
    );
  }
  function sprite(name, x, y, w, angle = 0) {
    pose(x, y, angle, w / 320, () =>
      ctx.drawImage(
        art[name],
        -160,
        name === "keys" ? -59 : -130,
        320,
        name === "keys" ? 118 : 260,
      ),
    );
  }
  function sparkle(x, y, r, color = cream, phase = 0) {
    pose(
      x,
      y,
      sin(time * 3 + phase) * 15,
      r * (0.82 + 0.18 * cos(time * 5 + phase)),
      () => {
        ctx.beginPath();
        ctx.moveTo(0, -1);
        for (let i = 0; i < 4; i++) {
          ctx.quadraticCurveTo(0.08, -0.08, 1, 0);
          ctx.rotate(PI / 2);
        }
        ctx.closePath();
        path(color, ink, Math.min(0.22, 5 / r));
      },
    );
  }
  function badge(s, x, y, r, color, angle, size, delay = 0) {
    pose(x, y, angle + sin(time * 4) * 3, pop((b - delay) / 0.8), () => {
      const star = (offset, f) => {
        ctx.beginPath();
        for (let i = 0; i < 32; i++) {
          const a = (i * PI) / 16,
            rad = i % 2 ? r * 0.82 : r;
          ctx.lineTo(offset + rad * cos(a), offset + rad * sin(a));
        }
        ctx.closePath();
        path(f, ink, 5);
      };
      star(8, ink);
      star(0, color);
      label(s, 0, size * 0.34, size, r * 1.52, ink);
    });
  }
  function wire(coords, color = cream) {
    ctx.beginPath();
    ctx.moveTo(coords[0], coords[1]);
    for (let i = 2; i < coords.length; i += 6)
      ctx.bezierCurveTo(...coords.slice(i, i + 6));
    path(null, ink, 23);
    path(null, color, 12);
  }
  function machineGroup(x, y, s) {
    pose(x, y, 0, s, () => {
      ctx.beginPath();
      ctx.ellipse(0, 249, 334, 38, 0, 0, TAU);
      path(ink);
      wire([
        -120, -134, -510, -362, -522, 90, -330, 53, -89, 6, -439, 303, -130,
        226,
      ]);
      wire(
        [90, -113, 502, -363, 524, -32, 353, 6, 209, 46, 401, 284, 445, 103],
        blue,
      );
      const landing = (i) =>
        75 * Math.max(0, 1 - b * 1.9 + i * 0.26) + 14 * sin(b * PI + i * 2);
      sprite(
        b % 4 > 3.3 ? "joy" : "happy",
        -64,
        -103 + landing(0),
        480,
        -11 + 3 * sin(b * 1.5),
      );
      sprite("heart", 191, 40 + landing(1), 393, 12 + 3 * cos(b * 1.4));
      sprite(
        b % 4 > 2.5 ? "code" : "wink",
        -229,
        100 + landing(2),
        304,
        8 - 4 * cos(b * 1.5),
      );
      sprite("keys", 65, 214 + 8 * beat, 393, -6 + sin(b * PI));
      sparkle(-350, -220, 55, cream);
      sparkle(-276, -287, 24, ink, 1);
      sparkle(365, 215, 52, lemon, 4);
      sparkle(-3, 59, 52, cream, 2);
    });
  }
  function banner(text, y, color = ink, txt = cream, delay = 1.65) {
    pose(mid, y, -2 + sin(time * 2) * 0.5, pop((b - delay) / 0.7), () => {
      ctx.font = "740 46px Body,sans-serif";
      const w = Math.min(934, ctx.measureText(text).width + 88);
      box(-w / 2, -53, w, 106, 53, color, ink, 5);
      label(text, 0, 16, 46, w - 55, txt, "Body");
    });
  }
  function count(v, delay = 0, len = 2.1) {
    return Math.round(v * out((b - delay) / len));
  }
  function header() {
    pose(96, 91, -6, 1, () => {
      box(-35, -29, 70, 57, 11, fg);
      line(-18, -11, -7, 0, colors[list[Math.floor(time / 4)]], 6);
      line(-7, 0, -18, 10, colors[list[Math.floor(time / 4)]], 6);
      line(3, 11, 17, 11, colors[list[Math.floor(time / 4)]], 6);
    });
    label("Agent Yearbook", 153, 107, 49, 510, fg, "Display", "left");
    label(
      d.demo ? "Demo " + d.year : d.year,
      915,
      105,
      41,
      262,
      fg,
      "Body",
      "right",
    );
    for (let j = 0; j < 5; j++) {
      const h = 7 + Math.abs(sin(time * 6 + j * 0.74)) * 18 + beat * 5;
      line(943 + j * 16, 90 - h, 943 + j * 16, 90 + h, fg, 9);
    }
  }
  function cover() {
    const a = 0.97 + 0.03 * pop(b / 0.85);
    pose(mid, 372, -4 + 2 * out(b), a, () => {
      label("My year", 0, -10, 207, 890);
      label("in agents.", 0, 160, 200, 937);
    });
    machineGroup(mid, 886, 1.02);
    badge(String(d.year), 842, 663, 133, lemon, 11, 71, 0.4);
    const intro = d.sessions
      ? pluralize(d.sessions, "session") +
        " across " +
        pluralize(d.sources.length, "AI tool")
      : d.agents
        ? pluralize(d.agents, "subagent run")
        : pluralize(d.commits, "Git commit");
    label(intro, mid, 1271, 54, 938, ink, "Body");
  }
  function sessions() {
    label(n(count(d.sessions)), mid, 368, 238, 938);
    appear(d.sessions === 1 ? "session" : "sessions", 515, 140, 0.2);
    const high = Math.max(...d.months),
      top = d.months.indexOf(high);
    const maxY = 946;
    for (let i = 0; i < 12; i++) {
      const h =
        (12 + (296 * d.months[i]) / high) * out((b - 0.35 - i * 0.13) / 1.4);
      const x = 81 + i * 78;
      if (h > 0 && d.months[i]) {
        box(x + 5, maxY - h + 7, 55, h, 12, ink);
        box(x, maxY - h, 55, h, 12, i === top ? lemon : blue, ink, 5);
      }
      label(months[i][0], x + 28, 1006, 39, 71, ink, "Body");
      if (i === top)
        pose(
          Math.min(922, Math.max(150, x + 28)),
          maxY - h - 56,
          -4,
          pop((b - 2.65) / 0.65),
          () => {
            box(-111, -45, 222, 86, 25, ink);
            label(n(high), 0, 16, 53, 194, lemon);
          },
        );
    }
    const coding = d.coding
      ? pluralize(d.coding, "coding session")
      : months[top] + " hit the top.";
    banner(coding, 1136, ink, cream, 2.4);
    label("Includes automated runs.", mid, 1277, 43, 892, ink, "Body");
  }
  function lineup() {
    appear("My top tools", 346, 142, -0.45);
    label("Ranked by sessions", mid, 433, 52, 880, ink, "Body");
    const dh = Math.min(191, 754 / track.length),
      origin = 864 - (dh * (track.length - 1)) / 2;
    track.forEach(([name, value], i) => {
      const f = out((b - 0.4 - i * 0.36) / 1.45),
        x = 82;
      pose(-1100 * (1 - f), origin + i * dh, 0, 1, () => {
        label(name, x, -6, 67, 580, ink, "Display", "left");
        label(n(value), 992, -6, 67, 300, ink, "Display", "right");
        const width = Math.max(
          18,
          ((903 * value) / track[0][1]) * out((b - 0.65 - i * 0.34) / 2),
        );
        box(x + 5, 24, width, 35, 16, ink);
        box(x, 18, width, 35, 16, [blue, coral, lemon, cream, mint][i], ink, 5);
      });
    });
    sparkle(871, 206, 59, lemon, 2);
    sparkle(947, 246, 27, cream);
  }
  function changing() {
    appear("The lead", 338, 157, -0.6);
    appear("changed.", 476, 157, 0.04);
    d.leads.forEach(([m, i, v], j) => {
      const p = pop((b - 0.5 - 1.35 * j) / 0.96);
      pose(mid, 705 + j * 355, j ? 3 : -4, p, () => {
        box(-432, -116, 890, 275, 36, ink);
        box(-444, -131, 890, 275, 36, j ? lemon : cream, ink);
        const x = j ? -381 : -142;
        sprite(
          j ? "joy" : "code",
          j ? 302 : -292,
          -4 + sin(b * PI + j) * 9,
          264,
          j ? 8 : -10,
        );
        label(months[m], x, -55, 43, 530, ink, "Body", "left");
        label(d.sources[i][0], x, 37, 90, 548, ink, "Display", "left");
        label(pluralize(v, "session"), x, 102, 47, 538, ink, "Body", "left");
      });
    });
    sparkle(920, 502, 67, cream);
    sparkle(120, 1210, 71, lemon, 1);
  }
  function record() {
    const cache = d.cached / d.tokens;
    label(brief(count(d.tokens)), mid, 358, 215, 934);
    appear(
      d.tokens === 1 ? "recorded token" : "recorded tokens",
      490,
      102,
      0.08,
    );
    pose(mid, 859, -7 + 2 * sin(b * 1.1), pop((b + 0.4) / 1.1), () => {
      box(-370, -252, 768, 558, 54, ink);
      box(-381, -267, 763, 554, 54, coral, ink);
      box(-382, -286, 766, 553, 54, cream, ink);
      pose(-69, -10, 0, 1, () => {
        disk(0, 0, 249, ink);
        for (let j = 0; j < 15; j++)
          disk(0, 0, 118 + j * 8, null, "#494061", 2);
        pose(0, 0, time * 74, 1, () => {
          for (let i = 0; i < 2; i++) {
            ctx.beginPath();
            ctx.arc(0, 0, 216, i * PI, i * PI + 0.65);
            path(null, "#ffffff40", 41);
          }
        });
        disk(0, 0, 169, null, blue, 48);
        if (cache) {
          ctx.beginPath();
          ctx.arc(
            0,
            0,
            169,
            -PI / 2,
            -PI / 2 + TAU * cache * out((b - 0.55) / 3),
          );
          ctx.lineCap = "butt";
          path(null, lemon, 48);
          ctx.lineCap = "round";
        }
        disk(0, 0, 123, pink);
        const share =
          cache > 0 && cache < 0.005
            ? "<1%"
            : cache > 0.995 && cache < 1
              ? ">99%"
              : Math.round(100 * cache) + "%";
        label(cache ? share : "AI", 0, -18, 81, 194, ink);
        disk(0, 10, 10, cream, ink, 4);
        label(cache ? "cached" : "tokens", 0, 69, 40, 180, ink, "Body");
      });
      disk(277, -101, 53, lavender, ink);
      pose(277, -101, 8 * sin(time * 2), 1, () => {
        wire([0, 0, 0, 0, 0, 0, 0, 135, -117, 202, -117, 202, -117, 202]);
        pose(-137, 208, -29, 1, () => box(-53, -24, 106, 48, 11, blue, ink));
      });
      [242, 268, 294].forEach((x) => line(x, -221, x, -177, ink, 12));
      disk(281, 175, 38, ink);
      disk(282, 175, 12 + 6 * beat, lemon);
    });
    sparkle(116, 697, 60, lemon);
    sparkle(948, 1059, 74, pink, 1);
    const lead =
      tokenLeader &&
      tokenLeader[2] &&
      d.sources.filter((s) => s[2] === tokenLeader[2]).length === 1;
    label(
      lead ? tokenLeader[0] + " led on tokens." : "Based on reported usage.",
      mid,
      1275,
      54,
      945,
      ink,
      "Body",
    );
  }
  function agents() {
    const number = d.agents || d.tools;
    label(n(count(number)), mid, 367, 217, 930);
    appear(
      (d.agents ? "subagent run" : "tool call") + (number === 1 ? "" : "s"),
      492,
      116,
      0.1,
    );
    const friends = [
      "happy",
      "wink",
      "heart",
      "code",
      "joy",
      "love",
      "heart",
      "wink",
      "happy",
    ];
    friends.forEach((name, i) => {
      const j = i % 3,
        row = Math.floor(i / 3);
      const at = b - 0.3 - 0.23 * i;
      const bounce = 22 * Math.abs(sin((b * PI) / 2 + j * 0.67 + row * 0.8));
      const y = 640 + row * 187 - bounce;
      pose(
        255 + j * 284 + 13 * sin(i + b),
        y,
        (j - 1) * 8 + 5 * sin(b * 2 + i),
        pop(at / 0.84),
        () => {
          sprite(name, 0, 72 * (1 - out(at / 0.8)), 247 + 26 * beat, 0);
        },
      );
    });
    banner(
      d.agents && d.tools
        ? pluralize(d.tools, "tool call")
        : d.turns
          ? pluralize(d.turns, "recorded turn")
          : "Behind the scenes",
      1215,
      ink,
      lemon,
      2.42,
    );
  }
  function calendar() {
    const isStreak = !d.gitDays && d.streak > 1;
    label(n(count(isStreak ? d.streak : d.days)), mid, 392, 275, 820);
    appear(
      isStreak ? "days in a row" : d.days === 1 ? "active day" : "active days",
      528,
      126,
      0.1,
    );
    const countDays = isStreak ? d.streak : d.days,
      cols = Math.ceil(Math.sqrt(countDays * 1.96)),
      rows = Math.ceil(countDays / cols);
    const size = Math.min(135, 885 / cols, 452 / rows);
    const lit = out((b - 0.35) / 4.5) * countDays;
    for (let i = 0; i < countDays; i++) {
      const x = mid + ((i % cols) - (cols - 1) / 2) * size;
      const y = 829 + (Math.floor(i / cols) - (rows - 1) / 2) * size;
      pose(x, y, 0, size / 65, () => {
        box(-27, -27, 54, 54, 12, i < lit ? ink : "#efffa4", ink, 4);
        if (i < lit) {
          line(-12, 0, -4, 9, lemon, 5);
          line(-4, 9, 12, -10, lemon, 5);
        }
      });
    }
    sparkle(912, 228, 63, cream);
    sparkle(127, 360, 42, pink, 2);
    if (d.gitDays) {
      banner(
        d.agentDays
          ? d.agentDays + " with AI · " + d.gitDays + " with Git"
          : "Days with Git commits",
        1170,
        ink,
        cream,
        2.1,
      );
      const overlap = d.agentDays + d.gitDays - d.days;
      const both = d.agentDays ? pluralize(overlap, "day") + " with both" : "";
      const streak = d.streak > 1 ? d.streak + "-day streak" : "";
      label(
        [both, streak].filter(Boolean).join(" · "),
        mid,
        1280,
        46,
        915,
        ink,
        "Body",
      );
      return;
    }
    banner(
      isStreak
        ? pluralize(d.days, "active day") + " in total"
        : "Including automated runs",
      1190,
      ink,
      cream,
      2.1,
    );
  }
  function rhythm() {
    const h = d.peak;
    const title =
      h < 5 || h >= 21
        ? "Night owls."
        : h < 9
          ? "Early birds."
          : h < 12
            ? "Early starts."
            : h < 17
              ? "Day shift."
              : "Late shift.";
    const hour = (h % 12 || 12) + (h < 12 ? " am" : " pm");
    for (let j = 0; j < 16; j++) {
      const x = 76 + ((j * 683) % 923),
        y = 479 + ((j * 217) % 578);
      sparkle(x, y, 16 + 9 * (j % 3), [cream, lemon, lavender][j % 3], j);
    }
    appear(title, 352, 158, -0.43);
    pose(mid, 743, 0, pop((b + 0.18) / 1.12), () => {
      disk(10, 19, 300, ink);
      disk(0, 0, 300, lavender, ink, 10);
      disk(0, 0, 258, cream, ink);
      for (let j = 0; j < 12; j++)
        pose(0, 0, j * 30, 1, () => line(0, -215, 0, -233, ink, 12));
      pose(0, 0, ((h % 12) * 30 + 360) * out(b / 2.88), 1, () =>
        line(0, 0, 0, -192, coral, 26),
      );
      pose(0, 0, 720 * out(b / 2.87), 1, () => line(0, 0, 0, -211, ink, 16));
      box(-154, -67, 308, 134, 26, ink);
      label(hour, 0, 31, 93, 275, lemon);
    });
    sparkle(818, 538, 90, lemon, 2);
    sparkle(265, 932, 67, pink);
    label(
      pluralize(d.starts, "session") + " in the " + hour + " hour.",
      mid,
      1168,
      58,
      948,
      cream,
    );
    label(
      d.tied
        ? "Tied for the most starts."
        : "Peak start time, including automated runs.",
      mid,
      1250,
      40,
      939,
      cream,
      "Body",
    );
  }
  function gitScene() {
    label(n(count(d.commits)), mid, 365, 224, 932);
    appear(d.commits === 1 ? "Git commit" : "Git commits", 502, 129, 0.1);
    pose(mid, 866, -3 + sin(time * 2), pop((b + 0.12) / 1), () => {
      box(-440, -254, 906, 565, 42, ink);
      box(-454, -274, 908, 562, 42, cream, ink, 7);
      label(
        pluralize(d.repos, "repository", "repositories"),
        -392,
        -181,
        56,
        560,
        ink,
        "Display",
        "left",
      );
      [coral, lemon, lavender].forEach((c, i) =>
        disk(247 + 63 * i, -201, 20, c, ink, 5),
      );
      line(-450, -138, 450, -138, ink);
      [d.added, d.removed].forEach((value, i) => {
        const y = -103 + i * 180;
        box(-414, y, 829, 162, 20, i ? pink : lemon);
        label(
          (i ? "−" : "+") + n(count(value, 1 + i * 0.35)),
          -382,
          y + 107,
          89,
          575,
          ink,
          "Display",
          "left",
        );
        label(
          i ? "removed" : "added",
          382,
          y + 98,
          42,
          189,
          ink,
          "Body",
          "right",
        );
      });
    });
    sparkle(937, 551, 74, lemon);
    sparkle(101, 1142, 75, cream);
    label("Code lines include manual edits.", mid, 1276, 47, 933, ink, "Body");
  }
  function finale() {
    const stats = [
      [d.sessions, "Sessions"],
      [d.agents, "Subagent runs"],
      [d.tokens, "Recorded tokens"],
      [d.tools, "Tool calls"],
      [d.commits, "Git commits"],
      [d.added, "Code lines added"],
      [d.days, "Active days"],
      [d.turns, "Recorded turns"],
    ]
      .filter((x) => x[0])
      .slice(0, 6);
    pose(358, 320, -3, 1, () => {
      label("That’s my", 0, -9, 118, 567);
      label(d.year + ".", 0, 142, 196, 570);
    });
    sprite(
      b > 5 ? "love" : "joy",
      824,
      335 + 14 * sin(b * 2),
      356,
      10 + 4 * sin(b * PI),
    );
    sparkle(692, 193, 48, lemon);
    sparkle(935, 485, 37, cream, 2);
    const cols = stats.length === 1 ? 1 : 2,
      rows = Math.ceil(stats.length / cols);
    const gap = 531 / rows,
      w = 908 / cols;
    box(78, 551, 943, 588, 44, ink);
    box(64, 536, 945, 583, 44, cream, ink, 7);
    stats.forEach(([val, title], i) => {
      const x = 117 + (i % cols) * w,
        y = 565 + Math.floor(i / cols) * gap + gap / 2;
      pose(x, y, 0, pop((b + 0.14 - i * 0.16) / 0.65), () => {
        label(brief(val), 0, 5, 96, w - 47, ink, "Display", "left");
        label(title, 0, 60, 39, w - 45, ink, "Body", "left");
      });
    });
    label("Make yours", mid, 1205, 48, 868, ink, "Body");
    label("yearbook.hammantlabs.com", mid, 1285, 67, 943, ink);
  }
  const scenes = {
    "My year": cover,
    Sessions: sessions,
    "My lineup": lineup,
    "Changing tools": changing,
    Tokens: record,
    "Subagents & tools": agents,
    Activity: calendar,
    "My rhythm": rhythm,
    Git: gitScene,
    Highlights: finale,
  };
  function frame(seconds) {
    time = Math.min(list.length * 4 - 0.0001, Math.max(0, seconds));
    const i = Math.floor(time / 4),
      name = list[i];
    b = (time - i * 4) * 2;
    beat = Math.exp(-6 * (b % 1));
    fg = name === "My rhythm" ? cream : ink;
    ctx.save();
    ctx.scale(ctx.canvas.width / W, ctx.canvas.height / H);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    box(0, 0, W, H, 0, colors[name]);
    header();
    const zoom = 1 + 0.022 * smooth(b / 8);
    pose(mid, 725, 0, zoom, () => {
      ctx.translate(-mid, -725);
      scenes[name]();
    });
    // A spinning die-cut wipe crosses the beat between chapters.
    if ((b > 7.32 && i < list.length - 1) || (b < 0.57 && i > 0)) {
      const next = b > 7.32;
      const u = next ? smooth((b - 7.32) / 0.68) : 1 - smooth(b / 0.57);
      const r = 1370 * u;
      pose(mid, 674, (next ? u : 2 - u) * 62, r / 100, () => {
        ctx.beginPath();
        for (let j = 0; j < 28; j++) {
          const a = (j * PI) / 14,
            k = j % 2 ? 77 : 100;
          ctx.lineTo(k * cos(a), k * sin(a));
        }
        ctx.closePath();
        path([lemon, lavender, coral, blue][(next ? i : i - 1) % 4], ink, 1.3);
        pose(0, 0, -62, 1, () => {
          line(-17, -10, -5, 0, ink, 4);
          line(-5, 0, -17, 10, ink, 4);
          line(3, 10, 17, 10, ink, 4);
        });
      });
    }
    ctx.restore();
  }
  return { list, seconds: 4 * list.length, frame };
}
