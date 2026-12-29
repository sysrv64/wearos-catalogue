// Regression suite over the scene graph before WFF serialization.
// The official WFF validator and APK checks are separate build.py steps.
const assert = require("node:assert/strict");
const { values, calc, raster, paint } = require("./proof");
const { heart, battery, steps, hour } = require("./face");
const { sites } = require("../Daylight/face");
const faces = Object.fromEntries(
  ["Daylight", "Sling", "Folio", "Orbit"].map((n) => [
    n,
    require("../" + n + "/face").make(),
  ]),
);
const { Daylight, Sling, Folio, Orbit } = faces;
const active = (f, v) =>
  f.layers.filter((d) => d.mode === "active" && (!d.cond || calc(d.cond, v)));
const slot = (v, k) => v["REFERENCE." + k];
const inbounds = (v, a, b) =>
  assert.ok(v >= a && v <= b, v + " outside " + [a, b]);
function* combinations(entries, i = 0) {
  if (i == entries.length) {
    yield {};
    return;
  }
  const [key, list] = entries[i];
  for (let x of list)
    for (let tail of combinations(entries, i + 1)) yield { [key]: x, ...tail };
}
let total = 0;
for (const f of Object.values(faces)) {
  let n = 0;
  const available = Object.entries(f.settings).map(([k, v]) => [
    k,
    Object.keys(v.choices),
  ]);
  for (const p of combinations([["tone", [0, 1, 2, 3]], ...available])) {
    let s = paint(f, p);
    assert(!/undefined|NaN|Infinity/.test(s));
    assert(paint(f, { ...p, ambient: true }).includes("<path"));
    n++;
  }
  const night = f.layers.filter((d) => d.mode === "ambient");
  assert(night.length > 0);
  assert(
    !/\[(SECOND|HEART_RATE|STEP_COUNT|BATTERY_PERCENT)\]/.test(
      JSON.stringify(night),
    ),
  );
  let max = 0;
  for (let m = 0; m < 1440; m += 17) {
    const time = [Math.floor(m / 60), m % 60, 0];
    const s = paint(f, { time, ambient: true });
    assert.equal(s, paint(f, { time: [time[0], time[1], 59], ambient: true }));
    const px = raster(s).pixels;
    let lit = 0;
    for (let i = 0; i < px.length; i += 4)
      if (px[i] + px[i + 1] + px[i + 2] > 0) lit++;
    max = Math.max(max, (100 * lit) / 480 / 480);
  }
  assert(max < 15);
  console.log(
    f.name,
    n,
    "style combinations evaluated in both modes. Max nonblack pixels in 85 AOD samples",
    max.toFixed(2) + "% of 480x480.",
  );
  total += n;
}
console.log("Style combinations across all faces", total);
let minimum = 500,
  compact = 0;
for (let i = 0; i < 1440; i++) {
  const time = [Math.floor(i / 60), i % 60, 0];
  for (let mode of [true, false]) {
    const data = { IS_24_HOUR_MODE: mode };
    const d = values(Daylight, { time, data });
    assert.equal(calc(hour, d), mode ? time[0] : time[0] % 12 || 12);
    inbounds(slot(d, "progress"), 0, 1);
    assert.equal(
      slot(d, "daylight"),
      +(i >= slot(d, "sunrise") && i < slot(d, "sunset")),
    );
    const o = values(Orbit, { time, data });
    const close = slot(o, "gap") < 115;
    if (close && mode) compact++;
    const show = active(Orbit, o);
    assert.equal(
      show.some((x) => x.kind === "pill"),
      close,
    );
    assert.equal(
      show.some((x) => x.kind === "text" && x.str === "[DAY]"),
      !close,
    );
    assert.equal(show.filter((x) => x.kind === "icon").length, 2);
    assert(
      show.some(
        (x) =>
          x.kind === "text" &&
          (x.str === "[DAY]" || (Array.isArray(x.str) && x.str[1] === "[DAY]")),
      ),
    );
    if (close) {
      const [pill] = show.filter((x) => x.kind === "pill" && x.w === 132);
      const px = calc(pill.x, o),
        py = calc(pill.y, o);
      const satellites = show.filter(
        (x) => x.kind === "circle" && x.r === 38 && !x.stroke,
      );
      assert.equal(satellites.length, 2);
      for (const shape of satellites) {
        const x = calc(shape.x, o),
          y = calc(shape.y, o);
        assert(Math.hypot(x - px, y - py) > 110);
        assert(
          Math.hypot(x - slot(o, "minute0"), y - slot(o, "minute1")) > 134,
        );
      }
    }
    if (!close) {
      for (const k of ["hour", "minute"])
        assert(
          Math.hypot(
            slot(o, "date0") - slot(o, k + 0),
            slot(o, "date1") - slot(o, k + 1),
          ) > 137,
        );
    }
    for (const calendar of ["yes", "no"]) {
      const v = values(Sling, { time, calendar, data });
      const r = (k) => slot(v, k);
      assert(r("dateslot") >= 0 && r("infoslot") >= 0);
      minimum = Math.min(minimum, r("span"));
      assert(r("span") > 110);
      for (const [what, radius] of [
        ["hour", 60],
        ["minute", 50],
        ["info", 46],
      ]) {
        const x = r(what + "0"),
          y = r(what + "1");
        assert(Math.hypot(x - 240, y - 240) + radius <= 202.001);
        if (calendar === "yes") {
          const dx = Math.max(0, Math.abs(x - r("date0")) - 62.5);
          const dy = Math.max(0, Math.abs(y - r("date1")) - 19);
          assert(Math.hypot(dx, dy) > radius);
        }
        if (what !== "info")
          assert(Math.hypot(x - r("info0"), y - r("info1")) > radius + 46);
      }
    }
  }
}
console.log(
  "1,440 minutes in 12h and 24h modes. Sling minimum badge clearance",
  (minimum - 110).toFixed(2),
  "units. Orbit compact minutes",
  compact,
);
for (const [formula, input] of [
  [heart, { HEART_RATE: 0 }],
  [battery, { BATTERY_PERCENT: -1 }],
  [steps, { STEP_COUNT: -1 }],
]) {
  assert.equal(calc(formula, input), "--");
}
assert.equal(calc(steps, { STEP_COUNT: 0 }), "0");
assert.equal(calc(heart, { HEART_RATE: 76.8 }), "77");
let checked = 0;
for (const year of [1900, 1999, 2000, 2025, 2026, 2028, 2100]) {
  for (
    let t = Date.UTC(year, 0, 1);
    t < Date.UTC(year + 1, 0, 1);
    t += 86400000
  ) {
    const day = new Date(t),
      date = [year, day.getUTCMonth() + 1, day.getUTCDate()];
    const v = values(Folio, { date });
    const nums = active(Folio, v)
      .filter((l) => l.kind === "text" && l.size === 19)
      .map((l) => +calc(l.str, v));
    assert.deepEqual(
      nums,
      [-3, -2, -1, 1, 2, 3].map((k) => new Date(t + k * 86400000).getUTCDate()),
    );
    for (let [markers, days] of [
      ["bookends", [1, 5]],
      ["rest", [6, 0]],
      ["none", []],
    ]) {
      const marks = active(Folio, values(Folio, { date, markers })).filter(
        (l) => l.kind === "circle" && l.r === 4.5,
      );
      assert.equal(
        marks.length,
        days.length - Number(days.includes(day.getUTCDay())),
      );
    }
    checked++;
  }
}
console.log("Folio dates checked against UTC calendar", checked);
for (let i = 0; i < sites.length; i++) {
  const site = sites[i];
  for (let m = 1; m <= 12; m++) {
    const v = values(Daylight, { city: "p" + i, date: [2028, m, 21] });
    assert.equal(slot(v, "site"), i);
    inbounds(slot(v, "progress"), 0, 1);
    inbounds(slot(v, "sunrise"), 0, 1439);
    inbounds(slot(v, "sunset"), 0, 1439);
    if (site[1])
      assert.equal(
        slot(values(Daylight, { data: { TIMEZONE_ID: site[1] } }), "site"),
        i,
      );
  }
}
const city = "p" + sites.findIndex((p) => p[0] === "Tromso");
for (const [m, expected] of [
  [6, 1],
  [12, 0],
]) {
  const polar = values(Daylight, { city, date: [2026, m, 21] });
  assert(Math.abs(slot(polar, "zenith")) >= 1);
  assert.equal(slot(polar, "daylight"), expected);
  const local = values(Daylight, { date: [2026, m, 21] });
  inbounds(slot(local, "sunrise"), expected ? 245 : 430, expected ? 265 : 450);
  inbounds(slot(local, "sunset"), expected ? 1160 : 965, expected ? 1190 : 995);
}
const missing = values(Daylight, { data: { TIMEZONE_ID: "Etc/UTC" } });
assert(active(Daylight, missing).some((l) => l.str === '"SELECT CITY"'));
console.log(
  "Daylight",
  sites.length,
  "cities across 12 months, polar day/night and unsupported zone passed.",
);
console.log(
  "PASS. Offline model tests only. Device rendering and sensor availability need hardware checks.",
);
