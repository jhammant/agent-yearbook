// Original vector artwork. All drawing, including the share card, stays local.
const ink = "#171420",
  cream = "#fff9eb",
  blue = "#435aff",
  pink = "#ff93c0";
const lemon = "#dafa54",
  coral = "#ff6849",
  lavender = "#c8b5ff",
  mint = "#95ead1";
const range = (n) => Array.from({ length: n }, (_, i) => i);
const stroke = `stroke="${ink}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"`;

function icon(key, size = 22) {
  const paths = {
    play: '<path fill="currentColor" stroke="none" d="M5.5 4.5a1.4 1.4 0 0 1 2.2-1.2l12 7.5a1.4 1.4 0 0 1 0 2.4l-12 7.5a1.4 1.4 0 0 1-2.2-1.2z"/>',
    pause: '<path d="M8 5v14M16 5v14" stroke-width="4"/>',
    left: '<path d="m11 5-7 7 7 7M4 12h16"/>',
    right: '<path d="m13 5 7 7-7 7M4 12h16"/>',
    stats: '<path d="M4.5 19V9m7.5 10V4m7.5 15v-7" stroke-width="3.6"/>',
    share: '<path d="M12 15V3m-5 5 5-5 5 5M5 12H4v8h16v-8h-1"/>',
    download: '<path d="M12 15V3m-5 7 5 5 5-5M4 16v4h16v-4"/>',
    copy: '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M5 16H3V3h12v2"/>',
    close: '<path d="m5 5 14 14M19 5 5 19"/>',
    replay: '<path d="M4 11a8 8 0 1 1 2 7M4 4v7h7"/>',
    external: '<path d="M5 19 19 5M6 5h13v13"/>',
    check: '<path d="m4 13 5 5 11-12"/>',
    lock: '<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  };
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">${paths[key]}</svg>`;
}

function drawing(body, box = "0 0 660 590", label = "") {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}" ${label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"'} class="drawing">
    <defs>
      <pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(32)"><circle cx="2" cy="2" r="1.7" fill="${ink}"/></pattern>
      <pattern id="scanlines" width="8" height="7" patternUnits="userSpaceOnUse"><path d="M0 1h8" stroke="white" opacity=".08" stroke-width="2"/></pattern>
    </defs>
    <g ${stroke}>${body}</g>
  </svg>`;
}

function glint(x, y, s, color = cream, angle = 0) {
  return `<path transform="translate(${x} ${y}) rotate(${angle}) scale(${s / 100})" fill="${color}" stroke-width="${Math.min(12, 350 / s)}" d="M0-50Q4-4 42 0Q4 4 0 50Q-4 4-42 0Q-4-4 0-50Z"/>`;
}

function burst(x, y, r, points, color, rotation = 0) {
  const coords = range(points * 2).map((i) => {
    const a = (i / points) * Math.PI;
    const radius = i % 2 ? r * 0.78 : r;
    return [
      Math.round(radius * Math.sin(a)),
      Math.round(radius * Math.cos(a)),
    ].join(",");
  });
  return `<polygon points="${coords.join(" ")}" fill="${color}" transform="translate(${x} ${y}) rotate(${rotation})"/>`;
}
function cord(d, color = ink, width = 13) {
  return `<path fill="none" d="${d}" stroke-width="${width}"/><path fill="none" d="${d}" stroke="${color}" stroke-width="${width - 7}"/>`;
}

function monitor(x, y, scale, rotation, casing, side, face, light = lemon) {
  const expression = {
    happy: `<rect x="68" y="71" width="20" height="41" rx="10"/><rect x="162" y="71" width="20" height="41" rx="10"/>
      <path d="M93 120q32 38 64 0" fill="none" stroke="${light}" stroke-width="11" stroke-linecap="round"/>`,
    wink: `<path d="m59 79 32 17-32 17m46 7h61" fill="none" stroke="${light}" stroke-width="15" stroke-linecap="square" stroke-linejoin="miter"/>`,
    heart:
      '<path d="M72 63h19V48h26v15h16V48h26v15h19v37h-15v14h-14v14h-15v15h-18v-15h-15v-14H86v-14H72Z"/>',
    joy: `<path d="m52 98 18-22 19 22m72 0 19-22 19 22" fill="none" stroke="${light}" stroke-width="13"/><path d="M95 116h60q-2 33-30 33t-30-33"/>`,
    code: `<path d="M91 68 60 98l31 29m68-59 31 30-31 29M137 62l-24 73" fill="none" stroke="${light}" stroke-width="12"/>`,
  };
  return `<g transform="translate(${x} ${y}) rotate(${rotation}) scale(${scale})">
    <path d="M-4 37Q-5 13 22 10l162-14q19-2 37 9l52 31 4 156q-1 15-14 19l-50 14-211-16Z" fill="${ink}" transform="translate(2 9)"/>
    <path d="M10 17 47-2q10-5 23-4l173 7q24 1 30 23l10 148q2 22-12 30l-37 18-180-7Z" fill="${side}"/>
    <path d="m243 55 35-13 5 130q2 22-12 30l-37 18Z" fill="url(#dots)" stroke="none" opacity=".62"/>
    <path d="m227 26 39-15" fill="none"/>
    ${range(6)
      .map(
        (i) =>
          `<path d="m255 ${91 + i * 10} 15-7" stroke-width="4.5" fill="none"/>`,
      )
      .join("")}
    <path d="M-5 43Q-4 16 21 15l192 5q29 1 31 28l6 147q1 27-25 28l-206-4q-22-1-23-27Z" fill="${casing}"/>
    <path d="M8 54v-9q1-16 15-17l102 2" fill="none" stroke="white" opacity=".6" stroke-width="5"/>
    <path d="M23 54Q26 41 39 40q84-5 164 3 16 2 18 18l4 89q0 20-19 21-92 4-166-1-18-2-19-17-4-50 2-99Z" fill="${side}" stroke-width="3.5"/>
    <path d="M31 64q1-14 15-15 80-5 150 3 17 1 18 16l4 74q1 19-17 20-86 4-155-1-15-1-16-17Q27 102 31 64Z" fill="${ink}" stroke-width="3"/>
    <path d="M46 82V69q0-4 8-5l33-1" fill="none" stroke="white" opacity=".26" stroke-width="6"/>
    <g fill="${light}" stroke="none">${expression[face]}</g>
    <rect x="32" y="56" width="180" height="103" fill="url(#scanlines)" stroke="none"/>
    <g transform="translate(18 182) rotate(1)" stroke-width="3">
      <path d="M0 19h68" stroke="white" opacity=".32"/>
      ${range(6)
        .map((i) => `<path d="m${i * 10 + 4} 5 -3 11"/>`)
        .join("")}
      <rect x="139" y="6" width="38" height="8" rx="3" fill="${ink}"/>
      <circle cx="197" cy="10" r="9" fill="${light}"/>
      <path d="M197 4v6" stroke-width="2.5"/>
    </g>
  </g>`;
}

function keyboard(x, y, scale, rotation, color = cream) {
  const rows = range(4)
    .map((j) =>
      range(11)
        .map((i) => {
          if (j === 3 && i >= 3 && i <= 7) return "";
          const key = i === 2 && j === 3 ? 123 : 18;
          const fill =
            i === 10 && j === 1 ? coral : j === 3 && i === 2 ? lemon : color;
          return `<rect x="${i * 21 + 12}" y="${j * 18 + 10}" width="${key}" height="14" rx="3" fill="${fill}" stroke-width="2.6"/>`;
        })
        .join(""),
    )
    .join("");
  return `<g transform="translate(${x} ${y}) rotate(${rotation}) scale(${scale}) skewX(-23)">
     <rect y="11" width="251" height="88" rx="10" fill="${ink}"/>
     <rect y="6" width="251" height="88" rx="10" fill="${blue}"/>
     <rect width="251" height="88" rx="10" fill="${cream}"/>${rows}</g>`;
}

function crew(year) {
  return drawing(`
    <ellipse cx="339" cy="508" rx="234" ry="37" fill="url(#dots)" stroke="none" opacity=".8"/>
    ${cord("M179 263C18 184 14 373 148 360S40 504 197 477", cream, 15)}
    ${cord("M425 187C575 81 680 215 553 256c-97 31 3 129 58 50", blue, 16)}
    ${cord("M253 400C201 521 484 576 553 464", ink)}
    ${glint(74, 137, 70, cream, -11)}${glint(117, 88, 33, ink, 9)}
    <path d="M222 78 204 47m49 24-1-39m28 47 17-30" fill="none" stroke-width="7"/>
    <g transform="translate(508 103) rotate(12)">
       ${burst(3, 6, 105, 13, ink, 5)}${burst(0, 0, 105, 13, lemon, 5)}
       <text y="16" text-anchor="middle" stroke="none" fill="${ink}" font-family="Display, sans-serif" font-size="52" font-weight="800" letter-spacing="-1">${year}</text>
    </g>
    <path d="M206 289h168l18 80H198Z" fill="${ink}"/>
    ${monitor(110, 151, 1.18, -10, cream, "#bfa8ea", "happy", lemon)}
    ${monitor(350, 226, 1.01, 10, coral, "#bb3d32", "heart", pink)}
    ${monitor(86, 320, 0.81, 9, blue, "#2e33a9", "wink", cream)}
    ${keyboard(250, 462, 1.08, -4)}
    ${glint(328, 342, 81, cream, 8)}
    ${glint(586, 497, 77, lemon, 9)}${glint(622, 453, 37, ink, -4)}
    <path d="m61 434-26 3m35 18-24 18m535-285 20-29m-6 45 33-11" stroke-width="6" fill="none"/>
  `);
}

function singleBot(face, casing, light, corner = "") {
  return drawing(
    `
    <ellipse cx="273" cy="394" rx="172" ry="26" fill="url(#dots)" stroke="none"/>
    ${cord("M333 287C515 222 518 377 380 358S259 478 137 388", cream, 15)}
    ${glint(64, 171, 69, lemon, -7)}${glint(103, 122, 35, ink, 10)}
    ${monitor(84, 126, 1.22, -9, casing, "#9482d9", face, light)}
    ${glint(411, 337, 61, cream, 13)}
    ${corner}
  `,
    "0 20 510 430",
  );
}

function cabinet(body, color = cream, title = "") {
  return drawing(
    `
    <rect x="24" y="64" width="557" height="352" rx="27" fill="${ink}"/>
    <rect x="17" y="54" width="557" height="352" rx="27" fill="${color}"/>
    <path d="M18 115h554"/>
    <g fill="${ink}" stroke="none" font-family="Body, sans-serif" font-weight="800">
      <text x="45" y="93" font-size="23">${title}</text>
    </g>
    <circle cx="478" cy="85" r="10" fill="${coral}"/>
    <circle cx="509" cy="85" r="10" fill="${lemon}"/>
    <circle cx="540" cy="85" r="10" fill="${lavender}"/>
    ${body}
    ${glint(554, 389, 61, lemon, 13)}
    ${glint(52, 43, 54, cream, -16)}${glint(89, 21, 29, ink, 9)}
  `,
    "0 0 600 440",
    title,
  );
}

function monthChart(months) {
  const top = Math.max(...months);
  const index = months.indexOf(top);
  const marks = months
    .map((v, i) => {
      const height = Math.max(2, (171 * v) / top);
      const x = 51 + i * 42;
      const y = 346 - height;
      return `<g>
      <title>${monthNames[i]} — ${num(v)} sessions</title>
      <g class="bar" style="animation-delay:${i * 0.025}s">
       <rect x="${x + 3}" y="${y + 2}" width="27" height="${height}" rx="5" fill="${ink}" stroke-width="2.4"/>
       <rect x="${x}" y="${y}" width="27" height="${height}" rx="5" fill="${i === index ? lemon : blue}" stroke-width="2.4"/>
      </g>
      <text x="${x + 15}" y="377" text-anchor="middle" font-family="Body, sans-serif" font-size="19" font-weight="800" stroke="none" fill="${ink}">${monthNames[i][0]}</text>
      ${i === index ? `<text x="${x + 14}" y="${y - 15}" text-anchor="middle" font-size="25" font-family="Display,sans-serif" font-weight="800" stroke="none" fill="${ink}">${short(v)}</text>` : ""}
    </g>`;
    })
    .join("");
  return cabinet(
    `<path d="M45 200H545M45 250H545M45 300H545" stroke-width="2.5" stroke-dasharray="4 10" opacity=".22"/>${marks}`,
    cream,
    "Sessions by month",
  );
}

function vinyl(total) {
  const cache = total.cached / total.tokens;
  const arc = cache * 100;
  return drawing(
    `
    <g transform="rotate(-7 285 259)">
      <rect x="39" y="59" width="492" height="392" rx="34" fill="${ink}"/>
      <rect x="33" y="47" width="492" height="392" rx="34" fill="${coral}"/>
      <rect x="42" y="38" width="492" height="386" rx="34" fill="${cream}"/>
      <circle cx="237" cy="230" r="166" fill="${ink}"/>
      ${range(10)
        .map(
          (i) =>
            `<circle cx="237" cy="230" r="${84 + i * 8}" fill="none" stroke="#514862" stroke-width="1.8"/>`,
        )
        .join("")}
      <circle cx="237" cy="230" r="113" stroke="${blue}" stroke-width="32" fill="none"/>
      ${arc ? `<circle cx="237" cy="230" r="113" stroke="${lemon}" stroke-width="32" stroke-linecap="butt" fill="none" pathLength="100" stroke-dasharray="${arc} 100" transform="rotate(-90 237 230)"/>` : ""}
      <circle cx="237" cy="230" r="74" fill="${pink}"/>
      <circle cx="237" cy="230" r="7" fill="${cream}"/>
      <g fill="${ink}" stroke="none" font-family="Display, sans-serif" font-weight="800" text-anchor="middle">
        <text x="237" y="211" font-size="34" letter-spacing="-1.5">${arc ? percent(total.cached, total.tokens) : short(total.tokens)}</text>
        <text x="237" y="266" font-size="21">${arc ? "cached" : "tokens"}</text>
      </g>
      <g fill="none" stroke-width="7"><path d="M444 86v38m16-38v38m16-38v38"/></g>
      <circle cx="466" cy="178" r="32" fill="${lavender}"/>
      ${cord("M466 178v91l-98 48", cream, 19)}
      <rect x="338" y="301" width="65" height="31" rx="6" fill="${blue}" transform="rotate(-24 370 316)"/>
      <circle cx="468" cy="373" r="22" fill="${ink}"/>
      <path d="m465 363 10 10-10 10Z" fill="${lemon}" stroke="none"/>
    </g>
    ${glint(79, 99, 92, lemon, 12)}${glint(522, 363, 64, pink, -11)}
  `,
    "0 -8 596 510",
  );
}

function clockArt(hours, peak) {
  const high = Math.max(...hours);
  const angle = peak * 15;
  const bars = hours
    .map(
      (v, i) => `<g transform="rotate(${i * 15} 270 246)">
    <title>${hourName(i)} — ${num(v)} starts</title>
    <path d="M270 97v${-Math.max(2, (49 * v) / high)}" stroke-width="17" stroke="${i === peak ? coral : ink}"/>
  </g>`,
    )
    .join("");
  return drawing(
    `
    <circle cx="278" cy="257" r="217" fill="${ink}"/>
    <circle cx="270" cy="246" r="217" fill="${cream}"/>
    ${bars}
    <circle cx="270" cy="246" r="126" fill="${lemon}"/>
    <path d="M270 246V142" transform="rotate(${angle} 270 246)" stroke-width="12"/>
    <rect x="202" y="209" width="136" height="74" rx="12" fill="${ink}"/>
    <text x="270" y="256" font-family="Display,sans-serif" font-size="35" font-weight="800" text-anchor="middle" fill="${cream}" stroke="none">${hourName(peak)}</text>
    ${["0", "6", "12", "18"].map((text, i) => `<text x="${[270, 515, 270, 23][i]}" y="${[18, 254, 494, 254][i]}" stroke="none" font-family="Body,sans-serif" fill="${ink}" font-weight="800" font-size="19" text-anchor="middle">${text}</text>`).join("")}
    ${glint(94, 85, 70, cream, -12)}${glint(465, 395, 90, pink, 7)}${glint(489, 338, 35, ink, -12)}
  `,
    "0 -10 540 520",
    "Session starts by hour",
  );
}

function wallCalendar(days, year) {
  const colors = ["#e6e0ec", "#a994ff", "#6943eb", ink];
  const max = Math.max(...Object.values(days));
  const months = range(12)
    .map((m) => {
      const first = new Date(Date.UTC(year, m, 1));
      const offset = (first.getUTCDay() + 6) % 7;
      const count = new Date(Date.UTC(year, m + 1, 0)).getUTCDate();
      const cells = range(count)
        .map((i) => {
          const date = new Date(Date.UTC(year, m, i + 1))
            .toISOString()
            .slice(0, 10);
          const n = days[date] || 0;
          const strength = n
            ? Math.max(1, Math.ceil((3 * Math.log(1 + n)) / Math.log(1 + max)))
            : 0;
          return `<rect x="${((offset + i) % 7) * 14}" y="${Math.floor((offset + i) / 7) * 14}" width="11" height="11" rx="2.5" fill="${colors[strength]}"><title>${date} — ${n ? "active" : "no activity"}</title></rect>`;
        })
        .join("");
      return `<g transform="translate(${52 + (m % 4) * 129} ${128 + Math.floor(m / 4) * 121})">
      <text font-family="Body,sans-serif" font-size="18" font-weight="800" y="-8" fill="${ink}">${monthNames[m].slice(0, 3)}</text>${cells}
    </g>`;
    })
    .join("");
  return drawing(
    `
    <rect x="24" y="49" rx="21" width="548" height="437" fill="${ink}"/>
    <rect x="18" y="40" rx="21" width="548" height="437" fill="${cream}"/>
    <path d="M19 83V61q0-21 21-21h505q21 0 21 21v22Z" fill="${coral}"/>
    ${range(9)
      .map(
        (i) =>
          `<rect x="${60 + 56 * i}" y="19" width="14" height="43" rx="7" fill="${ink}"/>`,
      )
      .join("")}
    <g stroke="none">${months}</g>
    ${glint(551, 451, 86, lemon, 8)}
  `,
    "0 0 600 504",
    `Active dates in ${year}`,
  );
}

function codeDiff(git) {
  const rows = Object.entries(git.languages).slice(0, 4);
  const sum = Object.values(git.languages).reduce((a, b) => a + b, 0);
  return cabinet(
    `
    <g stroke="none" font-family="Display,sans-serif" font-weight="800" font-size="44" letter-spacing="0">
      <rect x="39" y="134" width="513" height="66" rx="8" fill="${lemon}"/>
      <rect x="39" y="207" width="513" height="66" rx="8" fill="${pink}"/>
      <text x="62" y="183">+${num(git.added)}</text>
      <text x="62" y="256">−${num(git.removed)}</text>
      <g font-family="Body, sans-serif" font-weight="700" font-size="21" letter-spacing="0" text-anchor="end">
        <text x="529" y="175">added</text><text x="529" y="248">removed</text>
      </g>
    </g>
    <g stroke="none" font-family="Body, sans-serif" font-size="19" font-weight="750">
      ${rows
        .map(
          (
            [lang, n],
            i,
          ) => `<g transform="translate(${48 + (i % 2) * 255} ${321 + Math.floor(i / 2) * 41})">
       <circle r="8" cx="6" cy="-6" fill="${[blue, coral, "#8052cc", "#087f64"][i]}"/>
       <text x="23">${lang}  ${percent(n, sum)}</text></g>`,
        )
        .join("")}
    </g>
  `,
    cream,
    "Code changes",
  );
}

function monthlyMix(sources, months) {
  const top = sources.filter((s) => s.sessions).slice(0, 3);
  const palette = [blue, coral, lemon, lavender];
  const marks = months
    .map((n, i) => {
      const x = 51 + i * 42;
      let y = 314;
      const counts = top.map((s) => s.months[i]);
      counts.push(n - counts.reduce((a, b) => a + b, 0));
      const pieces = counts
        .map((v, j) => {
          if (!v) return "";
          const h = (150 * v) / n;
          y -= h;
          return `<rect x="${x}" y="${y}" width="27" height="${h}" fill="${palette[j]}" stroke-width="1.7"><title>${monthNames[i]} — ${top[j]?.name || "Others"} · ${num(v)}</title></rect>`;
        })
        .join("");
      return (
        pieces +
        `<text x="${x + 14}" y="341" text-anchor="middle" stroke="none" font-family="Body, sans-serif" font-size="19" font-weight="800">${monthNames[i][0]}</text>`
      );
    })
    .join("");
  const labels = top.map((s) => s.name);
  if (sources.filter((s) => s.sessions).length > 3) labels.push("Others");
  const key = labels
    .map(
      (name, i) =>
        `<g transform="translate(${37 + i * 131} 372)"><circle cx="8" cy="-5" r="8" stroke-width="2" fill="${palette[i]}"/><text x="21" font-size="15" textLength="${Math.min(98, name.length * 8.7)}" lengthAdjust="spacingAndGlyphs" stroke="none" font-family="Body,sans-serif" font-weight="750">${name}</text></g>`,
    )
    .join("");
  return cabinet(marks + key, cream, "Share of monthly sessions");
}
