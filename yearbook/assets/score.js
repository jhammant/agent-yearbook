// Original 120 bpm instrumental. Render once so seeking never restarts the tune.
function yearbookMusic(seconds, rate = 48000) {
  const song = new Float32Array(seconds * rate);
  const tau = 2 * Math.PI,
    sin = Math.sin;
  let seed = 6720;
  const noise = () =>
    (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2147483648 - 1;
  const hz = (k) => 440 * 2 ** ((k - 69) / 12);
  function put(at, len, synth) {
    const start = Math.round(rate * at),
      count = Math.min(Math.ceil(rate * len), song.length - start);
    for (let j = 0; j < count; j++) song[start + j] += synth(j / rate);
  }
  function note(at, key, len, amp, kind) {
    const w = tau * hz(key);
    const attack = kind === 0 ? 0.012 : 0.004;
    const decay = [2.1, 6, 3.8][kind];
    put(at, len, (t) => {
      const env =
        Math.min(1, t / attack, (len - t) * 25) * Math.exp(-t * decay);
      const a = w * t;
      const y =
        kind === 0
          ? 0.73 * sin(a) +
            0.26 * sin(a * 1.003) +
            0.2 * sin(2 * a + sin(a) * 0.45)
          : kind === 1
            ? sin(a + 1.52 * Math.exp(-t * 13) * sin(2 * a)) + 0.22 * sin(3 * a)
            : Math.tanh(1.34 * sin(a) + 0.4 * sin(a * 2) + 0.17 * sin(a * 3));
      return y * amp * env;
    });
  }
  const harmony = [
    [38, 53, 57, 60, 64],
    [43, 53, 57, 59, 64],
    [36, 52, 55, 59, 62],
    [41, 52, 55, 57, 60],
    [38, 53, 57, 60, 64],
    [43, 53, 57, 59, 62],
    [40, 55, 59, 62, 66],
    [45, 55, 59, 60, 64],
  ];
  const phrases = [
    [0, 0, 3, 2, 0, 4, 0, 3],
    [0, 2, 0, 0, 1, 0, 0, 0],
    [4, 0, 0, 3, 0, 2, 3, 0],
    [0, 1, 0, 0, 4, 0, 0, 0],
  ];
  const bars = seconds / 2;
  for (let bar = 0; bar < bars; bar++) {
    const end = bar === bars - 1,
      intro = bar === 0,
      breakBeat = bar % 8 === 6 && !end;
    const keys = end ? harmony[2] : harmony[bar % 8];
    const start = bar * 2;
    const comp = end ? [0] : breakBeat ? [0, 1.25] : [0, 0.758, 1.5];
    for (const off of comp)
      keys
        .slice(1)
        .forEach((key, i) =>
          note(
            start + off + i * 0.011,
            key,
            end ? 1.82 : 0.55,
            off ? 0.079 : 0.105,
            0,
          ),
        );
    for (const [off, delta, len] of end
      ? [[0, 0, 1.6]]
      : [
          [0, 0, 0.4],
          [0.75, 12, 0.2],
          [1, 0, 0.32],
          [1.63, 7, 0.23],
        ])
      note(start + off, keys[0] + delta, len, 0.32, 2);
    if (end) {
      [60, 64, 67, 71, 74, 79].forEach((k, i) =>
        note(start + i * 0.118, k, 1, 0.17, 1),
      );
    } else {
      phrases[bar % 4].forEach((deg, i) => {
        if (!deg) return;
        const off = start + i * 0.25 + (i % 2 ? 0.013 : 0);
        note(off, keys[deg] + (bar % 8 === 4 ? 0 : 12), 0.69, 0.143, 1);
        note(off + 0.376, keys[deg] + (bar % 8 === 4 ? 0 : 12), 0.45, 0.039, 1);
      });
    }
    for (const off of intro || end || breakBeat ? [0] : [0, 0.75, 1.25]) {
      put(
        start + off,
        0.39,
        (t) =>
          0.59 *
          Math.sin(tau * (49 * t + 2.3 * (1 - Math.exp(-t * 46)))) *
          Math.exp(-13 * t),
      );
    }
    if (!end && !intro && !breakBeat) {
      for (const off of [0.5, 1.5]) {
        let low = 0;
        put(start + off, 0.22, (t) => {
          const x = noise();
          low += 0.4 * (x - low);
          return (
            (0.21 * (x - low) + 0.1 * sin(tau * 175 * t)) * Math.exp(-20 * t) +
            0.13 * low * Math.exp(-11 * t)
          );
        });
      }
      for (let j = 0; j < 8; j++) {
        let prev = 0;
        put(start + j * 0.25 + (j % 2 ? 0.012 : 0), 0.13, (t) => {
          const x = noise(),
            h = x - prev;
          prev = x;
          return (j % 2 ? 0.045 : 0.017) * Math.exp(-t * 47) * h;
        });
      }
    }
    if (bar % 2 && !end) {
      let l = 0;
      put(start + 1.65, 0.35, (t) => {
        const x = noise();
        l += 0.32 * (x - l);
        return 0.15 * l * (t / 0.35) ** 2;
      });
    }
  }
  for (let i = 0; i < song.length; i++) {
    const dry = song[i];
    song[i] =
      0.92 *
      Math.tanh(dry * 1.52) *
      Math.min(1, i / (rate * 0.004), (song.length - i) / (rate * 0.28));
  }
  return song;
}
