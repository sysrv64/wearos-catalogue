const { addDataPanel } = require("../tools/data-panel");
const {
  Face,
  palette,
  eq,
  polarExpr,
  weekday,
  hour,
  zero,
} = require("../tools/face");
const { angles, scale, dist, reading, freeSlot } = require("../tools/hands");
function make() {
  const f = new Face("Orbit", "ANALOG", [10, 22, 37], {
    Sprout: ["#D4F793", "#F3FFE2", "#FFAE85", "#485238", "#1C240E"],
    Fjord: ["#93D7FF", "#EBF3FF", "#FFD391", "#344E65", "#11263A"],
    Quartz: ["#DBBCFF", "#FFF0FF", "#9FF5DF", "#514562", "#251834"],
    Biscuit: ["#FFD09F", "#FFF8E8", "#FF9393", "#624A36", "#312113"],
    Dahlia: ["#F8BCD7", "#FFF1F7", "#C4BAFF", "#584255", "#2F1C2C"],
    Glacier: ["#A3EDDC", "#ECF9FF", "#FFC99E", "#355862", "#162D32"],
    Solar: ["#FFD16B", "#FFF5D5", "#EFABB9", "#634D3A", "#382617"],
  });
  const [a, b, c, dim, base] = palette;
  f.setting("scale", "Minute marks", { full: "All", hours: "Hours only" });
  f.setting("seconds", "Seconds", { sweep: "Hand", dot: "Dot", off: "Off" });
  f.setting("readings", "Inside the rings", {
    health: "Heart and steps",
    clock: "Hour and minute",
    power: "Battery and steps",
    empty: "No data",
  });
  f.setting("calendar", "Floating date", { on: "Show", off: "Hide" });
  addDataPanel(f, {x:162,y:390,w:156,h:52,inset:true});
  const { hr, mn, gap } = angles(f);
  const anchor = (id, angle, r) =>
    polarExpr(angle, r).map((v, i) => f.ref(id + i, v));
  const [hx, hy] = anchor("hour", hr, 92),
    [mx, my] = anchor("minute", mn, 92);
  const [dx, dy, slot] = freeSlot(
    f,
    "date",
    [
      [325, 124],
      [157, 124],
      [324, 355],
      [155, 355],
      [240, 96],
      [240, 384],
      [96, 240],
      [384, 240],
    ],
    (x, y) =>
      dist(x, y, hx, hy) + " > 18769 && " + dist(x, y, mx, my) + " > 18769",
  );
  scale(f, "orbit", b, dim);
  const tip = polarExpr("[SECOND] * 6", 194);
  const seconds = () =>
    f.when(eq("seconds", "sweep"), () => f.line(240, 240, ...tip, 2.4, c));
  const ring = (x, y, r, col, w) => f.circle(x, y, r, col, w);
  // The smaller ring takes over when both hands agree. Neither number is
  // painted behind the other. Readings follow the opposite bisector.
  f.when(gap + " >= 115", () => {
    f.circle(hx, hy, 92, base);
    ring(hx, hy, 92, a, 14);
    ring(mx, my, 92, "#000000", 14);
    ring(mx, my, 92, b, 4.5);
    seconds();
    reading(f, "readings", hx, hy, 104, 33, a, a, {
      health: "pulse",
      power: "battery",
    });
    reading(f, "readings", mx, my, 122, 31, b, b, {
      health: "steps",
      power: "steps",
    });
    f.when(eq("readings", "clock"), () => {
      f.text(hx, hy, 125, 52, "[HOUR_1_12]", a, "soft");
      f.text(mx, my, 127, 46, zero("[MINUTE]"), b, "clock");
    });
  });
  f.when(gap + " < 115", () => {
    ring(...polarExpr(hr, 52), 52, a, 12);
    ring(mx, my, 92, "#000000", 11);
    ring(mx, my, 92, b, 4.5);
    seconds();
    f.circle(...polarExpr(hr, 104), 11, "#000000");
    f.circle(...polarExpr(hr, 104), 7, a);
  });
  for (const [ang, col, r, w] of [
    [hr, a, 12, 7],
    [mn, b, 8, 4],
  ]) {
    const end = "(abs(((" + ang + " + 45) % 90) - 45) < 6 ? 194 : 218)";
    const pin = polarExpr(ang, 184);
    const drawPin = () => {
      f.line(...pin, ...polarExpr(ang, end), w, col);
      f.circle(...pin, r + 4, "#000000");
      f.circle(...pin, r, col);
    };
    if (ang === hr) f.when(gap + " >= 115", drawPin);
    else drawPin();
  }
  f.when(
    gap + " >= 115 && " + slot + " >= 0 && " + eq("calendar", "on"),
    () => {
      f.text(dx, dy + " - 20", 57, 16, weekday, a, "tiny");
      f.text(dx, dy + " + 14", 62, 30, "[DAY]", b);
    },
  );
  f.when('[CONFIGURATION.seconds] != "off"', () => f.circle(...tip, 6.5, c));
  f.circle(240, 240, 11, "#000000");
  f.circle(240, 240, 6.5, c);
  f.when(gap + " < 115", () => {
    const left =
      "(" +
      hr +
      " + 0.5 * (((" +
      mn +
      " - " +
      hr +
      " + 540) % 360) - 180) + 180)";
    // Two satellite readouts flank a time capsule. Both clear the
    // outer minute ring even at the widest compact opening.
    const [x, y] = polarExpr(left, 110);
    const [ax, ay] = polarExpr(left + " + 56", 145);
    const [bx, by] = polarExpr(left + " - 56", 145);
    f.when(eq("readings", "health") + " || " + eq("readings", "power"), () => {
      f.circle(ax, ay, 38, base);
      f.circle(bx, by, 38, "#000000");
      ring(bx, by, 38, dim, 2);
    });
    reading(f, "readings", ax, ay, 64, 22, a, a, {
      health: "pulse",
      power: "battery",
    });
    reading(f, "readings", bx, by, 65, 21, b, b, {
      health: "steps",
      power: "steps",
    });
    f.when(eq("calendar", "on"), () => {
      f.pill(x, y + " + 43", 96, 31, "#000000");
      f.text(x, y + " + 43", 89, 15, [weekday, "[DAY]"], a, "tiny");
    });

    f.pill(x, y, 132, 52, base);
    f.text(x, y, 118, 28, [zero(hour), zero("[MINUTE]")], b);
  });
  f.mode = "ambient";
  scale(f, "orbit", "#A8ACA0", "#788072", true);
  f.circle(...polarExpr(hr, 59), 59, "#A6B599", 4);
  f.circle(mx, my, 92, "#B1B6AB", 2);
  f.circle(...polarExpr(hr, 118), 8, "#BAC7A7");
  f.circle(...polarExpr(mn, 184), 5, "#CBD0C2");
  f.circle(240, 240, 4, "#ADBBA4");
  return f;
}
module.exports = { make };
