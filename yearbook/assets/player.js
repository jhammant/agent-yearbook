// Only this small model crosses the public sharing boundary.
const yearbookRepo = "https://github.com/jhammant/agent-yearbook";
const makeCommand =
  "uvx --python 3.14 --from git+" +
  yearbookRepo +
  "@v1.2.0 agent-yearbook --open";
async function loadSprite(svg) {
  const image = new Image();
  image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  await image.decode();
  return image;
}

function movieMarkup(d, featured = false) {
  const chapters = filmChapters(d);
  const duration = chapters.length * 4;
  const share = typeof navigator.share === "function";
  return `<div class="movie">
   <div class="theatre">
    <button class="screen" aria-label="Play video"><canvas width="1080" height="1350" aria-label="Animated Agent Yearbook for ${d.year}"></canvas><span>${icon("play", 34)}</span></button>
    <div class="deck">
      <button class="transport" aria-label="Play video">${icon("play")}</button>
      <input type="range" min="0" step=".01" value="0" max="${duration}" aria-label="Video position">
      <output>0:00</output>
      <button class="audio" aria-label="Mute" aria-pressed="false">Sound</button>
    </div>
   </div>
   <div class="direct">
      <h3>All ${chapters.length} chapters in ${duration} seconds.</h3>
      <div class="cuts">${chapters.map((name, i) => `<button data-cut="${i}">${name}</button>`).join("")}</div>
      <div class="shareActions">
      ${featured ? `<a class="saveFilm" download="Agent Yearbook ${d.year}.mp4" href="https://yearbook.hammantlabs.com/media/agent-yearbook-v2.mp4">${icon("download")}Download full MP4</a>` : `<button class="saveFilm">${icon("download")}Download full video</button>`}
      <button class="linkFilm">${icon("copy", 19)} Copy interactive link</button>
      ${share ? '<button class="sendFilm">' + icon("share", 19) + "Share link</button>" : ""}</div>
      <div class="notice" role="status"></div>
      <p class="disclosure">Anyone with the link can see these totals, tool rankings, monthly activity, peak hour and Git counts where available. No day-by-day history, prompts, paths or project names.</p>
    </div>
  </div>`;
}

async function copyYearbook(value, notice, msg) {
  try {
    await navigator.clipboard.writeText(value);
    notice.textContent = msg;
  } catch {
    const el = document.createElement("textarea");
    el.readOnly = true;
    el.value = value;
    notice.replaceChildren("Select and copy", el);
    el.focus();
    el.select();
  }
}

function mountMovie(container, d, featured = false) {
  const get = (sel) => container.querySelector(sel);
  const screen = get(".screen"),
    canvas = get("canvas"),
    rangeBar = get("input"),
    transport = get(".transport"),
    sound = get(".audio"),
    notice = get(".notice"),
    save = get(".saveFilm");
  const link = featured ? yearbookSite + "JON2026" : recapLink(d);
  const output = get("output");
  const cuts = Array.from(container.querySelectorAll("[data-cut]"));
  let frameID,
    audio,
    music,
    source,
    mixer,
    film,
    recording,
    stopped = false;
  let elapsed = 0,
    origin = 0,
    running = false,
    muted = false,
    lastCut = -1;
  const clock = () => (audio ? audio.currentTime : performance.now() / 1000);
  const error = (message) => {
    notice.textContent = message;
  };
  function render() {
    film.frame(elapsed);
    rangeBar.value = elapsed;
    output.textContent = "0:" + String(Math.floor(elapsed)).padStart(2, "0");
    const cut = Math.min(cuts.length - 1, Math.floor(elapsed / 4));
    if (cut !== lastCut) {
      cuts.forEach((c, i) => c.setAttribute("aria-pressed", String(i === cut)));
      lastCut = cut;
    }
  }
  function buttons() {
    screen.classList.toggle("showing", running);
    const label = running ? "Pause video" : "Play video";
    transport.setAttribute("aria-label", label);
    screen.setAttribute("aria-label", label);
    transport.innerHTML = icon(running ? "pause" : "play");
    screen.querySelector("span").innerHTML = icon(
      film && elapsed >= film.seconds ? "replay" : "play",
      34,
    );
  }
  function pauseFilm() {
    running = false;
    cancelAnimationFrame(frameID);
    source?.stop();
    source?.disconnect();
    source = null;
    buttons();
  }
  function loop() {
    if (!running || stopped) return;
    elapsed = Math.min(film.seconds, Math.max(0, clock() - origin));
    render();
    if (elapsed >= film.seconds) {
      pauseFilm();
      if (recording) recording.finish(true);
    } else frameID = requestAnimationFrame(loop);
  }
  function prepareAudio() {
    if (!audio) {
      audio = new AudioContext({ sampleRate: 48000 });
      mixer = audio.createGain();
      mixer.connect(audio.destination);
      music = audio.createBuffer(1, 48000 * film.seconds, 48000);
      music.copyToChannel(yearbookMusic(film.seconds), 0);
    }
    mixer.gain.value = muted ? 0 : 1;
    return audio.resume();
  }
  function start() {
    if (stopped) return;
    if (elapsed >= film.seconds) elapsed = 0;
    origin = clock() - elapsed;
    if (audio) {
      source = audio.createBufferSource();
      source.buffer = music;
      source.connect(mixer);
      source.start(0, elapsed);
    }
    running = true;
    buttons();
    loop();
  }
  const ready = Promise.all([
    filmArtwork(loadSprite),
    document.fonts.load("800 100px Display"),
    document.fonts.load("740 40px Body"),
  ])
    .then(([art]) => {
      film = createFilm(canvas.getContext("2d", { alpha: false }), d, art);
      render();
      if (!featured && (!window.MediaRecorder || !canvas.captureStream)) {
        save.disabled = true;
        error(
          "Open in a browser with video recording support to export. You can still copy the link.",
        );
      }
      return true;
    })
    .catch(() => {
      error("The artwork didn’t load. Reopen this page to try again.");
      return false;
    });
  async function toggleFilm() {
    if (recording || !(await ready)) return;
    if (running) {
      pauseFilm();
      return;
    }
    try {
      await prepareAudio();
    } catch {
      error("Audio unavailable. Playing silently.");
    }
    if (!running && !recording) start();
  }
  screen.onclick = transport.onclick = toggleFilm;
  function seek(t) {
    if (!film || recording) return;
    const resume = running;
    pauseFilm();
    elapsed = t;
    render();
    buttons();
    if (resume && elapsed < film.seconds) start();
  }
  cuts.forEach((el, i) => (el.onclick = () => seek(i * 4 + (i ? 1.6 : 0))));
  rangeBar.oninput = () => seek(+rangeBar.value);
  sound.onclick = () => {
    muted = !muted;
    if (mixer) mixer.gain.value = muted ? 0 : 1;
    sound.textContent = muted ? "Muted" : "Sound";
    sound.setAttribute("aria-label", muted ? "Unmute" : "Mute");
    sound.setAttribute("aria-pressed", String(muted));
  };
  const currentLink = () =>
    get(".direct").dataset.shortUrl ||
    (/^\/S[0-9A-Za-z_-]{12}\/?$/.test(location.pathname) &&
    location.origin + "/" === yearbookSite
      ? location.href.split(/[?#]/)[0]
      : link);
  get(".linkFilm").onclick = () =>
    copyYearbook(currentLink(), notice, "Interactive link copied.");
  const send = get(".sendFilm");
  if (send)
    send.onclick = async () => {
      try {
        await navigator.share({
          title: "Agent Yearbook " + d.year,
          url: currentLink(),
        });
      } catch (e) {
        if (e.name !== "AbortError") get(".linkFilm").click();
      }
    };
  function lock(on) {
    for (const el of [screen, transport, rangeBar, sound, ...cuts])
      el.disabled = on;
    save.textContent = on ? "Cancel export" : "Download full video";
  }
  if (!featured)
    save.onclick = async () => {
      if (recording) {
        recording.finish(false);
        return;
      }
      if (!(await ready) || stopped) return;
      pauseFilm();
      save.disabled = true;
      let stream, destination, recorder;
      const release = () => {
        if (destination) mixer.disconnect(destination);
        stream?.getTracks().forEach((track) => track.stop());
        recording = null;
        save.disabled = false;
        lock(false);
      };
      try {
        await prepareAudio();
        if (stopped) return;
        elapsed = 0;
        render();
        stream = canvas.captureStream(30);
        if (!muted) {
          destination = audio.createMediaStreamDestination();
          mixer.connect(destination);
          stream.addTrack(destination.stream.getAudioTracks()[0]);
        }
        const types = muted
          ? [
              "video/mp4;codecs=avc1.42002a",
              "video/mp4",
              "video/webm;codecs=vp8",
              "video/webm",
            ]
          : [
              "video/mp4;codecs=avc1.42002a,mp4a.40.2",
              "video/mp4",
              "video/webm;codecs=vp8,opus",
              "video/webm",
            ];
        const mimeType = types.find((type) =>
          MediaRecorder.isTypeSupported(type),
        );
        if (!mimeType) throw Error("No encoder");
        recorder = new MediaRecorder(stream, {
          mimeType,
          videoBitsPerSecond: 7500000,
        });
        const parts = [];
        let complete = false;
        recorder.ondataavailable = (e) => {
          if (e.data.size) parts.push(e.data);
        };
        recorder.onerror = () => recording?.finish(false);
        recorder.onstop = () => {
          pauseFilm();
          release();
          if (stopped) return;
          if (!complete || !parts.length) {
            error("Export stopped. No partial video saved.");
            return;
          }
          const ext = mimeType.startsWith("video/mp4") ? "mp4" : "webm";
          const link = document.createElement("a");
          link.href = URL.createObjectURL(
            new Blob(parts, { type: "video/" + ext }),
          );
          link.download = "agent-yearbook-" + d.year + "." + ext;
          link.textContent = "Save " + ext.toUpperCase() + " again";
          notice.replaceChildren("Full video ready. ", link);
          link.click();
          setTimeout(() => URL.revokeObjectURL(link.href), 300000);
        };
        recorder.start(1000);
        recording = {
          finish(ok) {
            complete = ok;
            if (recorder.state !== "inactive") recorder.stop();
          },
        };
        lock(true);
        save.disabled = false;
        notice.textContent =
          "Creating the full " +
          film.seconds +
          "s video. Keep this tab visible.";
        start();
      } catch {
        pauseFilm();
        release();
        error(
          "Couldn’t start video export. Try a current Chrome or Safari browser.",
        );
      }
    };
  function background() {
    if (document.hidden) {
      recording?.finish(false);
      pauseFilm();
    }
  }
  document.addEventListener("visibilitychange", background);
  return {
    ready,
    dispose() {
      stopped = true;
      document.removeEventListener("visibilitychange", background);
      recording?.finish(false);
      pauseFilm();
      audio?.close();
    },
  };
}
