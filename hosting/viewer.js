const byId = (id) => document.getElementById(id);
const featuredPayload = JSON.parse(byId("featured").textContent);
const pathCode = location.pathname.split("/").filter(Boolean)[0] || "";
const isShort = /^S[0-9A-Za-z_-]{12}$/.test(pathCode);
const isExample = Boolean(featuredPayload) && !isShort;
const formatCount = (x) => x.toLocaleString("en-US");
const edition = byId("edition");

function displayYearbook(d) {
  const total = d.sessions
    ? formatCount(d.sessions) +
      " sessions across " +
      d.sources.length +
      " AI " +
      (d.sources.length === 1 ? "tool" : "tools")
    : d.agents
      ? formatCount(d.agents) + " subagent runs"
      : formatCount(d.commits) + " Git commits";
  const title = isExample
    ? "Jon’s year<br>in agents."
    : d.demo
      ? "A demo year<br>in agents."
      : "My year<br>in agents.";
  edition.innerHTML = movieMarkup(d, isExample);
  const direct = edition.querySelector(".direct");
  direct.insertAdjacentHTML(
    "afterbegin",
    `<p class="byline">${d.year} Agent Yearbook</p><h1>${title}</h1>
    <p class="captionLine">${total}.</p>`,
  );
  if (!isExample && !isShort) {
    direct
      .querySelector(".shareActions")
      .insertAdjacentHTML(
        "beforeend",
        '<button class="shorten">Create short link</button>',
      );
    direct
      .querySelector(".disclosure")
      .append(
        " Creating a short link saves this summary on the yearbook server.",
      );
  }
  const values = [
    [d.sessions, "sessions"],
    [d.coding, "in coding tools"],
    [d.agents, "subagent runs"],
    [d.tokens, "reported tokens"],
    [d.cached, "cache reads"],
    [d.tools, "tool calls"],
    [d.days, "active days"],
    [d.commits, "commits"],
    [d.added, "code lines added"],
    [d.removed, "code lines removed"],
  ];
  const table = d.sources.length
    ? `<table><thead><tr><th>AI tool</th><th>Sessions</th><th>Reported tokens</th></tr></thead>
   <tbody>${d.sources.map(([tool, runs, tokens]) => `<tr><th scope="row">${tool}</th><td>${formatCount(runs)}</td><td>${tokens ? formatCount(tokens) : "—"}</td></tr>`).join("")}</tbody></table>`
    : "";
  edition.insertAdjacentHTML(
    "beforeend",
    `<details class="totals"><summary>See the numbers and how they’re counted</summary>
    <p>${values
      .filter(([v]) => v)
      .map(([v, k]) => formatCount(v) + " " + k)
      .join(" · ")}</p>${table}
    <p>${isExample ? "Jon’s recap covers 2026 through 18 December, London time. " : ""}${d.gitDays ? `The calendar counts each date once. ${d.agentDays} days with AI activity, ${d.gitDays} with Git commits, ${d.agentDays + d.gitDays - d.days} with both. ` : ""}Sessions include automated runs. Token counts include cache reads and only cover reported usage. Git includes manual edits. <a href="${yearbookRepo}/blob/main/docs/counting.md">Counting rules</a></p></details>`,
  );
  mountMovie(edition, d, isExample);
  const shorten = edition.querySelector(".shorten");
  if (shorten)
    shorten.onclick = async () => {
      const notice = edition.querySelector(".notice");
      shorten.disabled = true;
      try {
        const body = packRecap(d);
        const digest = await crypto.subtle.digest(
          "SHA-256",
          new TextEncoder().encode(body),
        );
        const hash = Array.from(new Uint8Array(digest), (x) =>
          x.toString(16).padStart(2, "0"),
        ).join("");
        const response = await fetch(yearbookSite + "api/links", {
          method: "POST",
          headers: { "x-amz-content-sha256": hash },
          body,
          credentials: "omit",
          signal: AbortSignal.timeout(12000),
        });
        if (!response.ok) throw Error();
        const key = await response.text();
        if (!/^S[0-9A-Za-z_-]{12}$/.test(key)) throw Error();
        const url = yearbookSite + key;
        direct.dataset.shortUrl = url;
        history.replaceState(null, "", url);
        shorten.remove();
        await copyYearbook(url, notice, "Short link copied. " + url);
      } catch {
        notice.textContent =
          "Couldn’t create a short link. The full interactive link still works.";
        shorten.disabled = false;
      }
    };
}
byId("command").textContent = makeCommand;
byId("copyCmd").onclick = () =>
  copyYearbook(makeCommand, byId("confirm"), "Command copied.");
try {
  displayYearbook(unpackRecap(featuredPayload || pathCode));
} catch {
  edition.innerHTML =
    '<h1>Incomplete link.</h1><p>Ask the sender for their full yearbook link, or <a href="https://yearbook.hammantlabs.com/">play Jon’s year</a>.</p>';
}
