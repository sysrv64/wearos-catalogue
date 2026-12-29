// Common declarative scene for the WFF emitter and the offline preview tests.
const { seq } = require("./shapes");
const fmt = (n) => String(n).padStart(2, "0");
const num = (n) => Math.round(n * 10000) / 10000;
const palette = seq(5).map((i) => "[CONFIGURATION.palette." + i + "]");
const cfg = (k) => "[CONFIGURATION." + k + "]";
const eq = (k, v) => cfg(k) + ' == "' + v + '"';
const polar = (a, r, c = 240) => [
  num(c + r * Math.sin((a * Math.PI) / 180)),
  num(c - r * Math.cos((a * Math.PI) / 180)),
];
const polarExpr = (a, r) => [
  "240 + (" + r + ") * sin(rad(" + a + "))",
  "240 - (" + r + ") * cos(rad(" + a + "))",
];
const table = (key, values) =>
  values
    .slice(0, -1)
    .map((v, i) => key + " == " + i + " ? " + v + " : ")
    .join("") + values.at(-1);
const weekday =
  "(" +
  table("([DAY_OF_WEEK] - 1)", [
    '"SUN"',
    '"MON"',
    '"TUE"',
    '"WED"',
    '"THU"',
    '"FRI"',
    '"SAT"',
  ]) +
  ")";
const hour = "([IS_24_HOUR_MODE] ? [HOUR_0_23] : [HOUR_1_12])";
const zero = (e) => 'numberFormat("00", ' + e + ")";
const badge = {
  heart:
    "M20 32 C16 28 4 20 4 13 C4 4 14 1 20 9 C26 1 36 4 36 13 C36 20 24 28 20 32Z",
  steps:
    "M8 20 C0 5 16 0 18 11 L18 20Z M9 23 H18 V27 C18 33 9 33 9 27Z M22 16 V7 C24 -3 40 1 32 16Z M22 19 H31 V24 C31 30 22 30 22 24Z",
  bolt: "M23 3 Q26 0 25 5 L22 17 H30 Q33 17 31 20 L17 36 Q14 39 15 35 L18 23 H10 Q7 23 9 20Z",
};
function iconSVG(id, c) {
  if (badge[id]) return '<path fill="' + c + '" d="' + badge[id] + '"/>';
  const up = id === "rise";
  return (
    '<g fill="none" stroke="' +
    c +
    '" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M6 31H34 M3 26H7 M33 26H37 M8 15L11 18 M32 15L29 18 M12 26A8 8 0 0 1 28 26"/><path d="' +
    (up ? "M20 15V6 M16 10L20 6L24 10" : "M20 6V15 M16 11L20 15L24 11") +
    '"/></g>'
  );
}
class Face {
  constructor(name, kind, preview, palettes) {
    this.name = name;
    this.kind = kind;
    this.preview = preview;
    this.palettes = palettes;
    this.settings = {};
    this.vars = {};
    this.layers = [];
    this.mode = "active";
    this.cond = "";
  }
  setting(key, label, choices, first = Object.keys(choices)[0]) {
    this.settings[key] = { label, choices, first };
  }
  ref(id, formula) {
    if (id in this.vars) throw Error(id);
    this.vars[id] = formula;
    return "[REFERENCE." + id + "]";
  }
  when(condition, body) {
    const prev = this.cond;
    this.cond = prev ? "(" + prev + ") && (" + condition + ")" : condition;
    body();
    this.cond = prev;
  }
  add(kind, props) {
    this.layers.push({ kind, mode: this.mode, cond: this.cond, ...props });
  }
  circle(x, y, r, c, stroke = 0, alpha = 255) {
    this.add("circle", { x, y, r, c, stroke, alpha });
  }
  line(x, y, x2, y2, w, c, alpha = 255) {
    this.add("line", { x, y, x2, y2, w, c, alpha });
  }
  pill(x, y, w, h, c, alpha = 255) {
    this.add("pill", { x, y, w, h, c, alpha });
  }
  text(x, y, w, size, str, c, font = "lower", alpha = 255, nativeTimeFormat = null) {
    // Retain the existing declarative expression for offline proof; nativeTimeFormat
    // is used only by audited fixed-size clock text in the WFF exporter.
    this.add("text", { x, y, w, size, str, c, font, alpha,
      ...(nativeTimeFormat ? { nativeTimeFormat } : {}) });
  }
  icon(id, x, y, size, c) {
    this.add("icon", { id, x, y, size, c });
  }
  date(x, y, fg, chip, ink) {
    this.text("(" + x + ") - 30", y, 65, 18, weekday, fg, "tiny");
    this.pill("(" + x + ") + 29", y, 50, 38, chip);
    this.text("(" + x + ") + 29", y, 44, 19, "[DAY]", ink);
  }
}
const heart =
  '(clamp([HEART_RATE],0,240) > 0 ? numberFormat("0", round(clamp([HEART_RATE],0,240))) : "--")';
const steps = '([STEP_COUNT] >= 0 ? numberFormat("0", [STEP_COUNT]) : "--")';
const battery =
  '([BATTERY_PERCENT] >= 0 ? numberFormat("0", [BATTERY_PERCENT]) : "--")';
module.exports = {
  Face,
  fmt,
  num,
  palette,
  cfg,
  eq,
  polar,
  polarExpr,
  table,
  weekday,
  hour,
  zero,
  iconSVG,
  heart,
  steps,
  battery,
  seq,
};
