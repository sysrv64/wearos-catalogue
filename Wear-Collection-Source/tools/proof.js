// Reference renderer for the subset of WFF expressions emitted by the four
// trusted local JS modules. No external XML or scripts are read here.
const { Resvg } = require("@resvg/resvg-js");
const fs = require("node:fs");
const { iconSVG, fmt } = require("./face");
const {panelProof}=require("./data-panel");
const { move, dot, path, rect, group } = require("./shapes");
const outlines = require("./outlines.json");
const funcs = {
  ...Object.fromEntries(
    "abs sin cos tan floor round sqrt acos pow"
      .split(" ")
      .map((k) => [k, Math[k]]),
  ),
  rad: (x) => (x * Math.PI) / 180,
  deg: (x) => (x * 180) / Math.PI,
  clamp: (v, a, b) => Math.max(a, Math.min(b, v)),
  numberFormat: (spec, n) => String(Math.round(n)).padStart(spec.length, "0"),
};
const cache = new Map();
function calc(expr, vars) {
  if (typeof expr !== "string") return expr;
  if (!cache.has(expr)) {
    const js = expr.replace(
      /\[([a-zA-Z0-9_.]+)\]/g,
      (_, k) => 'v["' + k + '"]',
    );
    const fn = Function(
      ...Object.keys(funcs),
      "v",
      '"use strict";return (' + js + ");",
    );
    cache.set(expr, fn.bind(null, ...Object.values(funcs)));
  }
  const result = cache.get(expr)(vars);
  if (result === undefined || (typeof result === "number" && !isFinite(result)))
    throw Error("Invalid value in " + expr);
  return result;
}
function values(f, over = {}) {
  const [h, m, s] = over.time || f.preview;
  const [y, mo, d] = over.date || [2026, 12, 26];
  const day = new Date(Date.UTC(y, mo - 1, d));
  const vars = {
    DAY: d,
    MONTH: mo,
    YEAR: y,
    DAY_OF_WEEK: day.getUTCDay() + 1,
    DAY_OF_YEAR: 1 + (day - Date.UTC(y, 0, 1)) / 86400000,
    DAYS_IN_MONTH: new Date(Date.UTC(y, mo, 0)).getUTCDate(),
    HOUR_0_23: h,
    HOUR_0_11: h % 12,
    HOUR_1_12: h % 12 || 12,
    MINUTE: m,
    SECOND: s,
    IS_24_HOUR_MODE: true,
    TIMEZONE_ID: "Asia/Almaty",
    TIMEZONE_OFFSET_MINUTES_DST: 300,
    HEART_RATE: 72,
    STEP_COUNT: 6824,
    BATTERY_PERCENT: 74,
    "WEATHER.IS_AVAILABLE": true,
    "WEATHER.IS_ERROR": false,
    "WEATHER.TEMPERATURE": -8,
    "WEATHER.TEMPERATURE_UNIT": 1,
    ...over.data,
  };
  for (const [k, v] of Object.entries(f.settings))
    vars["CONFIGURATION." + k] = over[k] ?? v.first;
  Object.values(f.palettes)[over.tone || 0].forEach(
    (c, i) => (vars["CONFIGURATION.palette." + i] = c),
  );
  for (const [k, expr] of Object.entries(f.vars))
    vars["REFERENCE." + k] = calc(expr, vars);
  return vars;
}
function letters(text, style, cap, x, y, c, max) {
  const glyphs = outlines[style];
  let width = 0,
    body = "";
  for (const ch of String(text)) {
    if (ch === " ") {
      width += 460;
      continue;
    }
    const [p, , adv] = glyphs[ch];
    body += move(width, 0, path(p, c));
    width += adv;
  }
  const k = Math.min(cap / 1432, max / width);
  return move(
    x - (width * k) / 2,
    y + 716 * k,
    group("scale(" + k + " " + -k + ")", body),
  );
}
function paint(face, over = {}) {
  const v = values(face, over);
  const background = dot(240, 240, 240, "#000000");
  let out = "";
  const mode = over.ambient ? "ambient" : "active";
  for (const d of face.layers) {
    if (d.mode !== mode || (d.cond && !calc(d.cond, v))) continue;
    const x = calc(d.x, v),
      y = calc(d.y, v),
      c = d.c.startsWith("#") ? d.c : calc(d.c, v);
    let s;
    if (d.kind === "circle")
      s = d.stroke
        ? '<circle cx="' +
          x +
          '" cy="' +
          y +
          '" r="' +
          d.r +
          '" fill="none" stroke="' +
          c +
          '" stroke-width="' +
          d.stroke +
          '"/>'
        : dot(x, y, d.r, c);
    if (d.kind === "line")
      s = path(
        "M" + x + " " + y + " L" + calc(d.x2, v) + " " + calc(d.y2, v),
        "none",
        'stroke="' + c + '" stroke-width="' + d.w + '" stroke-linecap="round"',
      );
    if (d.kind === "pill")
      s = rect(x - d.w / 2, y - d.h / 2, d.w, d.h, d.h / 2, c);
    if (d.kind === "icon")
      s = move(
        x - d.size / 2,
        y - d.size / 2,
        group("scale(" + d.size / 40 + ")", iconSVG(d.id, c)),
      );
    if (d.kind === "text") {
      const label = Array.isArray(d.str)
        ? d.str.map((e) => calc(e, v)).join(d.str[1] === "[DAY]" ? " " : ":")
        : calc(d.str, v);
      s = letters(
        label,
        d.font,
        d.size,
        Math.round(x - d.w / 2) + d.w / 2,
        Math.round(y),
        c,
        d.w,
      );
    }
    if (!s) throw Error(d.kind);
    out +=
      d.alpha < 255 ? '<g opacity="' + d.alpha / 255 + '">' + s + "</g>" : s;
  }
  if(!over.ambient && face.dataInset && v["CONFIGURATION.data_panel"] !== "original"){
    const {scale,dy}=face.dataInset;
    out=move(240,240+dy,group("scale("+scale+")",move(-240,-240,out)));
  }
  return background+out+panelProof(face,over,v);
}
function raster(body, w = 480, h = 480, size = 480) {
  return new Resvg(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
      w +
      " " +
      h +
      '" width="' +
      w +
      '" height="' +
      h +
      '">' +
      body +
      "</svg>",
    { fitTo: { mode: "width", value: size } },
  ).render();
}
function png(name, body, size = 1440, w = 480, h = 480) {
  fs.writeFileSync(name + ".png", raster(body, w, h, size).asPng());
}
module.exports = { calc, values, paint, raster, png };
