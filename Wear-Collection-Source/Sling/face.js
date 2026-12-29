const { addDataPanel } = require("../tools/data-panel");
const {
  Face,
  palette,
  eq,
  polarExpr,
  hour,
  zero,
  num,
  seq,
} = require("../tools/face");
const { angles, scale, dist, reading, freeSlot } = require("../tools/hands");
function make() {
  const f = new Face("Sling", "ANALOG", [10, 20, 31], {
    Mint: ["#A2F5D9", "#A4C9FF", "#E0FCF5", "#233A54", "#142F28"],
    Orchid: ["#DBB7FF", "#FFC2E4", "#FBEDFF", "#522C42", "#291D38"],
    Marigold: ["#FFDF91", "#FFA18C", "#FFF0DA", "#522A1D", "#382C17"],
    Pool: ["#A1DAFF", "#8CECCF", "#ECFAFF", "#163D38", "#132D41"],
    Dahlia: ["#F9C1DA", "#BDAAFF", "#FFF1F8", "#4A305B", "#382031"],
    Citrus: ["#E5EF91", "#FFCE91", "#FFFAD9", "#554229", "#354016"],
    Glacier: ["#8BEBDD", "#B8E0FF", "#EDFFFC", "#243C59", "#143738"],
  });
  const [a, b, c, navy, shadow] = palette;
  f.setting("bridge", "Connection", {
    ribbon: "Ribbon",
    fine: "Fine line",
    none: "None",
  });
  f.setting("seconds", "Seconds", {
    ride: "Along the ribbon",
    rim: "At the edge",
    off: "Off",
  });
  f.setting("scale", "Minute marks", { full: "All", hours: "Hours only" });
  f.setting("reading", "Extra dial", {
    pulse: "Heart rate",
    steps: "Steps",
    battery: "Battery",
    off: "Off",
  });
  f.setting("calendar", "Floating date", { yes: "Show", no: "Hide" });
  addDataPanel(f, {x:162,y:390,w:156,h:52,inset:true});
  const ref = (k, v) => f.ref(k, v);
  const { hr, mn, gap } = angles(f);
  // Separate the badges radially before their silhouettes can overlap.
  const wide = ref("wide", "clamp((" + gap + " - 48) / 17.0, 0, 1)");
  const rh = ref("rh", "25 + 101 * " + wide),
    rm = ref("rm", "152 - 10 * " + wide);
  const pair = (key, angle, r) =>
    polarExpr(angle, r).map((v, i) => ref(key + i, v));
  const [hx, hy] = pair("hour", hr, rh),
    [mx, my] = pair("minute", mn, rm);
  const vx = ref("vx", mx + " - " + hx),
    vy = ref("vy", my + " - " + hy);
  const length = ref("span", "sqrt(pow(" + vx + ", 2) + pow(" + vy + ", 2))");
  const bend = ref(
    "bend",
    "clamp(102.0 / clamp(" + length + ", 1, 480), 0, 0.44)",
  );
  // Cubic Bezier in local coordinates. Perpendicular basis (vy,-vx).
  const point = (along, side) => [
    hx +
      " + " +
      vx +
      " * (" +
      along +
      ") + " +
      vy +
      " * " +
      bend +
      " * (" +
      side +
      ")",
    hy +
      " + " +
      vy +
      " * (" +
      along +
      ") - " +
      vx +
      " * " +
      bend +
      " * (" +
      side +
      ")",
  ];
  const sample = (t) =>
    point(
      num(0.96 * t + 0.12 * t * t - 0.08 * t * t * t),
      num(3 * t * (1 - t) * (1 - 2 * t)),
    );
  const checks = [0.25, 0.5, 0.75].map((v, i) =>
    sample(v).map((expr, k) => ref("curve" + i + k, expr)),
  );
  const anchors = [
    [283, 91],
    [190, 374],
    [128, 342],
    [352, 138],
    [128, 138],
    [352, 342],
    [89, 240],
    [391, 240],
    [240, 88],
    [240, 392],
  ];
  const clear = (x, y, info = false) =>
    [
      dist(x, y, hx, hy) + " > " + (info ? 13225 : 16900),
      dist(x, y, mx, my) + " > " + (info ? 11236 : 14400),
      ...checks.map((pt) => dist(x, y, ...pt) + " > 5625"),
    ].join(" && ");
  const [dx, dy, ds] = freeSlot(f, "date", anchors, clear);
  const [px, py, ps] = freeSlot(
    f,
    "info",
    anchors.slice(1).concat([anchors[0]]),
    (x, y) =>
      clear(x, y, true) +
      " && (" +
      eq("calendar", "no") +
      " || " +
      ds +
      " < 0 || " +
      dist(x, y, dx, dy) +
      " > 14400)",
  );
  scale(f, "sling", c, b);
  f.when(eq("calendar", "yes") + " && " + ds + " >= 0", () =>
    f.date(dx, dy, a, shadow, a),
  );
  f.when('[CONFIGURATION.reading] != "off" && ' + ps + " >= 0", () => {
    f.circle(px, py, 46, shadow);
    reading(f, "reading", px, py, 78, 25, c, a, {
      pulse: "pulse",
      battery: "battery",
      steps: "steps",
    });
  });
  // A short polyline samples the same cubic as the seconds bead.
  f.when(eq("bridge", "ribbon"), () => {
    for (let i = 3; i < 29; i++) {
      const t = i / 32;
      const next = (i + 1) / 32;
      const pts = [...sample(t), ...sample(next)];
      const width = num(44 * (1 - (i + 0.5) / 32) ** 2 + 6);
      f.line(...pts, width, a);
      f.line(...pts, width, b, Math.round(255 * t));
    }
  });
  f.when(eq("bridge", "fine"), () => {
    for (let i = 1; i < 20; i++)
      f.line(...sample(i / 20), ...sample((i + 1) / 20), 4, c);
  });
  const ride =
    "(" +
    eq("seconds", "ride") +
    ' && [CONFIGURATION.bridge] != "none" && ' +
    length +
    " > 153)";
  f.when(ride, () => {
    const t =
      "((72 + (" +
      length +
      " - 134) * [SECOND] / 60.0) / clamp(" +
      length +
      ",1,480))";
    const p = point(
      "0.96 * " + t + " + 0.12 * pow(" + t + ",2) - 0.08 * pow(" + t + ",3)",
      "3 * " + t + " * (1 - " + t + ") * (1 - 2 * " + t + ")",
    );
    f.circle(...p, 15, "#000000");
    f.circle(...p, 9.5, c);
  });
  f.when(gap + " >= 65", () => f.line(hx, hy, ...polarExpr(hr, 218), 10, a));
  f.when(gap + " < 65 && " + gap + " > 5", () =>
    f.line(...polarExpr(hr, 208), ...polarExpr(hr, 218), 10, a),
  );
  f.line(mx, my, ...polarExpr(mn, 218), 4, b);
  f.circle(hx, hy, 60, a);
  f.circle(mx, my, 50, navy);
  f.text(hx, hy, 108, 55, "[HOUR_1_12]", "#061B19", "soft");
  f.text(mx, my, 88, 40, zero("[MINUTE]"), b, "clock");
  f.when('[CONFIGURATION.seconds] != "off" && !' + ride, () => {
    const end = polarExpr("6 * [SECOND]", 219);
    f.circle(...end, 10, "#000000");
    f.circle(...end, 6.5, c);
  });
  f.mode = "ambient";
  scale(f, "sling", "#8EA79F", "#6B7D89", true);
  f.circle(hx, hy, 54, "#8BB4A3", 2.8);
  f.circle(mx, my, 48, "#8899B0", 2);
  f.text(hx, hy, 98, 46, "[HOUR_1_12]", "#B3CFC3", "night");
  f.text(mx, my, 85, 37, zero("[MINUTE]"), "#AEBFDA", "night");
  return f;
}
module.exports = { make };
