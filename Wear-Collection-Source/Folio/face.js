const { addDataPanel } = require("../tools/data-panel");
const {
  Face,
  palette,
  eq,
  polar,
  polarExpr,
  hour,
  zero,
  weekday,
  seq,
} = require("../tools/face");
function make() {
  const f = new Face("Folio", "DIGITAL", [19, 30, 50], {
    Lilac: ["#F3E8FF", "#D4B9FF", "#FFB5CE", "#282130", "#281341"],
    Lagoon: ["#DEF8FA", "#8EDDDD", "#FFC795", "#182C32", "#062D34"],
    Honey: ["#FFF7E1", "#F6D883", "#FFA991", "#332915", "#322000"],
    Rose: ["#FFE8EE", "#FFBAD5", "#B4E3F9", "#37202C", "#390E20"],
    Forest: ["#EDF9DB", "#B8DB92", "#F1C98A", "#202E24", "#263E24"],
    Dusk: ["#F4E9FF", "#BCAEF9", "#F6B4CE", "#2D273F", "#302047"],
    Graphite: ["#F3F5F7", "#BBC8D1", "#A3DDE3", "#242A30", "#19272C"],
  });
  const [bright, accent, dots, base, ink] = palette;
  f.setting("markers", "Week markers", {
    bookends: "Monday and Friday",
    rest: "Saturday and Sunday",
    none: "None",
  });
  f.setting("track", "Seconds", {
    ticks: "Ticks",
    arc: "Continuous",
    off: "Off",
  });
  f.setting("window", "Day strip", { week: "Seven days", near: "Three days" });
  addDataPanel(f, {x:211,y:389,w:124,h:52});
  const leap = "(([YEAR] % 4 == 0 && [YEAR] % 100 != 0) || [YEAR] % 400 == 0)";
  // Only March needs the leap test. January always follows a 31-day month.
  const before = f.ref(
    "priorLength",
    "[MONTH] == 3 ? (" +
      leap +
      " ? 29 : 28) : (([MONTH] == 5 || [MONTH] == 7 || [MONTH] == 10 || [MONTH] == 12) ? 30 : 31)",
  );
  const angles = [200, 222, 245, 270, 295, 318, 340];
  const ticks = (from, to, start, end, r, c, w, a = 255) => {
    for (let j = 0; j < end - start; j++)
      f.line(
        ...polar(from + ((to - from) * j) / (end - start), r),
        ...polar(from + ((to - from) * (j + 1)) / (end - start), r),
        w,
        c,
        a,
      );
  };
  for (let j = 1; j < 7; j++)
    f.when(j === 3 || j === 4 ? "[DAY] > 0" : eq("window", "week"), () =>
      ticks(angles[j - 1], angles[j], 0, 5, 187, base, 3),
    );
  for (let j = 0; j < 7; j++) {
    const [x, y] = polar(angles[j], 187),
      shift = j - 3;
    if (!shift) {
      f.pill(x + 30, y, 120, 56, accent);
      f.text(x + 2, y, 47, 24, "[DAY]", ink, "soft");
      f.text(x + 53, y, 56, 16, weekday, ink, "tiny");
      continue;
    }
    const offset = "([DAY] + (" + shift + "))";
    const actual =
      "(" +
      offset +
      " < 1 ? " +
      offset +
      " + " +
      before +
      " : (" +
      offset +
      " > [DAYS_IN_MONTH] ? " +
      offset +
      " - [DAYS_IN_MONTH] : " +
      offset +
      "))";
    const dow = "(([DAY_OF_WEEK] + " + (shift + 6) + ") % 7)";
    f.when(Math.abs(shift) > 1 ? eq("window", "week") : "[DAY] > 0", () => {
      f.circle(x, y, 31, "#000000");
      const alpha = Math.round(255 - 42 * Math.abs(shift));
      f.circle(x, y, 25, base, 0, alpha);
      f.text(
        x,
        y,
        42,
        19,
        'numberFormat("0", ' + actual + ")",
        accent,
        "lower",
        alpha,
      );
      f.when(
        "(" +
          eq("markers", "bookends") +
          " && (" +
          dow +
          " == 1 || " +
          dow +
          " == 5)) || (" +
          eq("markers", "rest") +
          " && (" +
          dow +
          " == 0 || " +
          dow +
          " == 6))",
        () => {
          f.circle(x + 22, y - 18, 8, "#000000");
          f.circle(x + 22, y - 18, 4.5, dots);
        },
      );
    });
  }
  f.when(eq("track", "ticks"), () => {
    for (let i of seq(61)) {
      const a = 30 + i * 2;
      function mark(alpha) {
        if (i % 5) f.circle(...polar(a, 223), 1.65, accent, 0, alpha);
        else f.line(...polar(a, 218), ...polar(a, 226), 3, accent, alpha);
      }
      mark(123);
      f.when("[SECOND] > " + i, () => mark(255));
    }
  });
  f.when(eq("track", "arc"), () => ticks(30, 150, 0, 36, 223, accent, 4, 150));
  f.when("!(" + eq("track", "off") + ")", () => {
    const pt = polarExpr("30 + 2 * [SECOND]", 223);
    f.circle(...pt, 10, "#000000");
    f.circle(...pt, 6.5, dots);
  });
  function time(ambient) {
    f.text(
      283,
      172,
      226,
      117,
      zero(hour),
      ambient ? "#B8B2BB" : bright,
      ambient ? "night" : "soft",
      255,
      ambient ? "hh" : null,
    );
    f.text(
      283,
      308,
      226,
      117,
      zero("[MINUTE]"),
      ambient ? "#A49BAC" : accent,
      ambient ? "night" : "soft",
      255,
      ambient ? "mm" : null,
    );
  }
  time(false);
  f.mode = "ambient";
  time(true);
  f.circle(78, 240, 42, "#766C82", 2);
  f.text(78, 223, 62, 14, weekday, "#A8A0B2", "tiny");
  f.text(78, 253, 60, 26, "[DAY]", "#B6AFC0", "night");
  return f;
}
module.exports = { make };
