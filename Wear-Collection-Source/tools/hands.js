const {
  polar,
  polarExpr,
  eq,
  seq,
  heart,
  steps,
  battery,
  weekday,
} = require("./face");
function angles(f) {
  const hr = f.ref("hr", "[HOUR_0_11] * 30 + [MINUTE] * 0.5");
  const mn = f.ref("mn", "[MINUTE] * 6");
  const gap = f.ref(
    "gap",
    "abs(((" + hr + " - " + mn + " + 540) % 360) - 180)",
  );
  return { hr, mn, gap };
}
function scale(f, style, ink, dim, ambient = false) {
  for (const i of seq(60)) {
    let major = i % 5 === 0,
      card = i % 15 === 0;
    if (ambient && !major) continue;
    if (style === "orbit") {
      if (card) {
        f.text(...polar(i * 6, 211), 45, 20, '"' + (i / 5 || 12) + '"', ink);
        continue;
      }
      if (i % 15 === 1 || i % 15 === 14) continue;
    }
    const item = () => {
      if (major)
        f.line(
          ...polar(i * 6, card ? 202 : 209),
          ...polar(i * 6, 221),
          ambient ? 4 : 6,
          card ? ink : dim,
        );
      else f.circle(...polar(i * 6, 219), style === "orbit" ? 2 : 2.35, dim);
    };
    if (ambient || major) item();
    else f.when(eq("scale", "full"), item);
  }
}
// Candidate centers must clear both moving hands and all other selected badges.
// Month/day labels stay horizontal as their anchor changes.
function freeSlot(f, id, candidates, checks) {
  const tests = candidates.map(([x, y]) => checks(x, y));
  const slot = f.ref(
    id + "slot",
    tests.map((t, i) => "(" + t + ") ? " + i + " : ").join("") + "-1",
  );
  const coord = (k) =>
    f.ref(
      id + k,
      candidates
        .map((pt, i) => slot + " == " + i + " ? " + pt[k] + " : ")
        .join("") + "240",
    );
  return [coord(0), coord(1), slot];
}
const dist = (x, y, u, v) =>
  "(pow((" + x + ") - (" + u + "), 2) + pow((" + y + ") - (" + v + "), 2))";
function reading(f, option, x, y, w, sz, color, accent, options) {
  for (const [value, kind] of Object.entries(options))
    f.when(eq(option, value), () => {
      const [source, icon] = {
        pulse: [heart, "heart"],
        steps: [steps, "steps"],
        battery: [battery, "bolt"],
      }[kind];
      f.text(
        x,
        "(" + y + ") - " + Math.round(sz * 0.52),
        w,
        kind === "steps" ? sz * 0.82 : sz,
        source,
        color,
      );
      f.icon(
        icon,
        x,
        "(" + y + ") + " + Math.round(sz * 0.8),
        Math.round(sz * 1.25),
        accent,
      );
    });
}
module.exports = { angles, scale, freeSlot, dist, reading };
