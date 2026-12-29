const { addDataPanel } = require("../tools/data-panel");
// Approximate solar noon and hour angle at apparent sunrise. East-positive
// longitude, local civil date, and current watch offset including DST.
// Equations and assumptions are documented in README.md.
const {
  Face,
  palette,
  eq,
  cfg,
  num,
  hour,
  zero,
  seq,
} = require("../tools/face");
const sites = [
  ["Almaty", "Asia/Almaty", 43.24, 76.89],
  ["Astana", "", 51.17, 71.43],
  ["Shymkent", "", 42.32, 69.59],
  ["Aktobe", "Asia/Aqtobe", 50.28, 57.17],
  ["Atyrau", "Asia/Atyrau", 47.11, 51.91],
  ["Bishkek", "Asia/Bishkek", 42.87, 74.57],
  ["Tashkent", "Asia/Tashkent", 41.3, 69.24],
  ["Moscow", "Europe/Moscow", 55.75, 37.62],
  ["Saint Petersburg", "", 59.94, 30.32],
  ["Yekaterinburg", "Asia/Yekaterinburg", 56.84, 60.6],
  ["Novosibirsk", "Asia/Novosibirsk", 55.03, 82.92],
  ["Berlin", "Europe/Berlin", 52.52, 13.4],
  ["London", "Europe/London", 51.51, -0.13],
  ["Paris", "Europe/Paris", 48.86, 2.35],
  ["Madrid", "Europe/Madrid", 40.42, -3.7],
  ["Rome", "Europe/Rome", 41.9, 12.5],
  ["Kyiv", "Europe/Kyiv", 50.45, 30.52],
  ["Warsaw", "Europe/Warsaw", 52.23, 21.01],
  ["Helsinki", "Europe/Helsinki", 60.17, 24.94],
  ["Tromso", "", 69.65, 18.96],
  ["Istanbul", "Europe/Istanbul", 41.01, 28.98],
  ["Dubai", "Asia/Dubai", 25.2, 55.27],
  ["Delhi", "Asia/Kolkata", 28.61, 77.21],
  ["Bangkok", "Asia/Bangkok", 13.76, 100.5],
  ["Singapore", "Asia/Singapore", 1.35, 103.82],
  ["Beijing", "", 39.9, 116.41],
  ["Shanghai", "Asia/Shanghai", 31.23, 121.47],
  ["Tokyo", "Asia/Tokyo", 35.68, 139.69],
  ["Seoul", "Asia/Seoul", 37.57, 126.98],
  ["Sydney", "Australia/Sydney", -33.87, 151.21],
  ["Auckland", "Pacific/Auckland", -36.85, 174.76],
  ["New York", "America/New_York", 40.71, -74.01],
  ["Chicago", "America/Chicago", 41.88, -87.63],
  ["Denver", "America/Denver", 39.74, -104.99],
  ["Los Angeles", "America/Los_Angeles", 34.05, -118.24],
  ["San Francisco", "", 37.77, -122.42],
  ["Toronto", "America/Toronto", 43.65, -79.38],
  ["Mexico City", "America/Mexico_City", 19.43, -99.13],
  ["Sao Paulo", "America/Sao_Paulo", -23.55, -46.63],
  ["Cairo", "Africa/Cairo", 30.04, 31.24],
  ["Cape Town", "", -33.92, 18.42],
  ["Johannesburg", "Africa/Johannesburg", -26.2, 28.05],
];
function make() {
  const f = new Face("Daylight", "DIGITAL", [10, 9, 30], {
    Apricot: ["#FFF2DC", "#FFAD7B", "#FFE6A1", "#F59A8C", "#30151B"],
    Ice: ["#E1F6FF", "#83C9FF", "#BCFFED", "#BAADFF", "#112432"],
    Blossom: ["#FFF1FB", "#FC9FC9", "#FFD1DE", "#CAA7FF", "#321529"],
    Meadow: ["#F3FFDD", "#B0D989", "#E6FFA1", "#7EDAB3", "#162717"],
    Dusk: ["#F8E9FF", "#BFA5F2", "#FFDBA8", "#F6AECD", "#2B203B"],
    Firelight: ["#FFF5D9", "#F5C465", "#FFAA8C", "#B9D7F1", "#392620"],
    Tide: ["#E7FFF5", "#69DDC6", "#DBFBC4", "#95BDF6", "#183235"],
  });
  const [ink, accent, sun, late, base] = palette;
  const opts = { auto: "Time zone representative" };
  sites.forEach(([name], i) => (opts["p" + i] = name));
  f.setting("city", "Solar city", opts);
  f.setting("plot", "Sky chart", {
    bars: "Daylight bars",
    points: "Dotted horizon",
  });
  f.setting("calendar", "Date", { yes: "Show", no: "Hide" });
  addDataPanel(f, {x:156,y:365,w:168,h:56});
  const ref = (k, v) => f.ref(k, v);
  const fallback =
    sites
      .map(([, tz], i) =>
        tz ? '[TIMEZONE_ID] == "' + tz + '" ? ' + i + " : " : "",
      )
      .join("") + "-1";
  const city = ref(
    "site",
    sites.map((_, i) => eq("city", "p" + i) + " ? " + i + " : ").join("") +
      fallback,
  );
  const select = (key) =>
    sites
      .map((row, i) => city + " == " + i + " ? " + row[key] + " : ")
      .join("") + "0";
  const lat = ref("lat", "rad(" + select(2) + ")"),
    lon = ref("lon", select(3));
  const leap = "(([YEAR] % 4 == 0 && [YEAR] % 100 != 0) || [YEAR] % 400 == 0)";
  const g = ref(
    "gamma",
    "6.283185307 * ([DAY_OF_YEAR] - 1) / (" + leap + " ? 366.0 : 365.0)",
  );
  const et = ref(
    "equation",
    "229.18 * (0.000075 + 0.001868*cos(" +
      g +
      ") - 0.032077*sin(" +
      g +
      ") - 0.014615*cos(2*" +
      g +
      ") - 0.040849*sin(2*" +
      g +
      "))",
  );
  const dec = ref(
    "declination",
    "0.006918 - 0.399912*cos(" +
      g +
      ") + 0.070257*sin(" +
      g +
      ") - 0.006758*cos(2*" +
      g +
      ") + 0.000907*sin(2*" +
      g +
      ") - 0.002697*cos(3*" +
      g +
      ") + 0.00148*sin(3*" +
      g +
      ")",
  );
  const noon = ref(
    "noon",
    "720 - 4*" + lon + " - " + et + " + [TIMEZONE_OFFSET_MINUTES_DST]",
  );
  const z = ref(
    "zenith",
    "(cos(rad(90.833)) - sin(" +
      lat +
      ") * sin(" +
      dec +
      ")) / (cos(" +
      lat +
      ") * cos(" +
      dec +
      "))",
  );
  const half = ref("halfday", "4 * deg(acos(clamp(" + z + ", -1, 1)))");
  const rise = ref(
    "sunrise",
    "(round(" + noon + " - " + half + ") + 2880) % 1440",
  );
  const set = ref(
    "sunset",
    "(round(" + noon + " + " + half + ") + 2880) % 1440",
  );
  const elapsed = ref(
    "elapsed",
    "([HOUR_0_23] * 60 + [MINUTE] - " + rise + " + 1440) % 1440",
  );
  const len = ref("duration", "(" + set + " - " + rise + " + 1440) % 1440");
  const day = ref(
    "daylight",
    z +
      " <= -1 ? 1 : (" +
      z +
      " >= 1 ? 0 : (" +
      elapsed +
      " < " +
      len +
      " ? 1 : 0))",
  );
  const prog = ref(
    "progress",
    "abs(" +
      z +
      ") >= 1 ? ([HOUR_0_23] * 60 + [MINUTE])/1440.0 : (" +
      day +
      " == 1 ? " +
      elapsed +
      "/clamp(" +
      len +
      ",1,1440) : (" +
      elapsed +
      " - " +
      len +
      ") / clamp(1440.0 - " +
      len +
      ",1,1440))",
  );
  f.when(city + " >= 0", () => {
    // Compose two tonal layers; the second fades in behind the marker.
    for (const i of seq(27)) {
      const t = i / 26,
        x = num(240 + (i - 13) * 13.35),
        y = num(148 - 100 * Math.pow(Math.sin(Math.PI * t), 1.15));
      const baseAlpha = Math.round(117 - 53 * t);
      for (const [mode, low] of [
        ["bars", 156.5],
        ["points", y + 4.6],
      ]) {
        f.when(eq("plot", mode), () => {
          f.line(x, y + 4.5, x, low, 9, late, baseAlpha);
          f.when(prog + " >= " + num(t), () => {
            f.line(x, y + 4.5, x, low, 9, accent);
            f.line(x, y + 4.5, x, low, 9, sun, Math.round(t * 252));
          });
        });
      }
    }
    const x = "66.45 + 347.1 * " + prog,
      y = "148 - 100 * pow(clamp(sin(3.14159265 * " + prog + "), 0, 1), 1.15)";
    f.circle(x, y, 25, "#000000");
    f.circle(x, y, 20, sun);
    f.when(day + " == 0", () =>
      f.circle("(" + x + ") + 7", "(" + y + ") - 6", 16, "#000000"),
    );
    const solar = (v) => [
      zero(
        "([IS_24_HOUR_MODE] ? floor(" +
          v +
          "/60) : ((floor(" +
          v +
          "/60)+11)%12)+1)",
      ),
      zero("(" + v + " % 60)"),
    ];
    f.when("abs(" + z + ") < 1", () => {
      f.icon("rise", 84, 193, 38, accent);
      f.text(145, 193, 81, 18, solar(rise), sun, "tiny");
      f.icon("set", 320, 193, 38, late);
      f.text(381, 193, 81, 18, solar(set), late, "tiny");
    });
    f.when("abs(" + z + ") >= 1", () =>
      f.text(
        240,
        192,
        270,
        19,
        day + ' == 1 ? "POLAR DAY" : "POLAR NIGHT"',
        accent,
      ),
    );
  });
  f.when(city + " < 0", () => {
    f.icon("rise", 240, 100, 64, accent);
    f.text(240, 163, 320, 21, '"SELECT CITY"', sun);
  });
  const stamp = [zero(hour), zero("[MINUTE]")];
  f.text(240, 289, 385, 94, stamp, ink, "soft");
  f.when(eq("calendar", "yes") + " && " + eq("data_panel", "original"), () => f.date(240, 394, sun, accent, base));
  f.mode = "ambient";
  f.text(240, 289, 385, 94, stamp, "#BDB6AC", "night", 255, "hh:mm");
  f.when(eq("calendar", "yes"), () =>
    f.text(240, 175, 100, 16, [weekdayName(), "[DAY]"], "#918A83", "tiny"),
  );
  return f;
}
function weekdayName() {
  return require("../tools/face").weekday;
}
module.exports = { make, sites };
