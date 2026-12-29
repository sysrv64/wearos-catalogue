const fs = require("node:fs");
const { xml } = require("./xml");
const { writeFixtureProofs } = require("./data-panel");
const { paint, png } = require("./proof");
const { move, rect } = require("./shapes");
const names = ["Daylight", "Sling", "Folio", "Orbit"];
let grid = rect(0, 0, 2000, 1000, 0, "#202124");
for (const [i, name] of names.entries()) {
  const f = require("../" + name + "/face").make();
  fs.mkdirSync(name+"/previews",{recursive:true});
  xml(f);
  writeFixtureProofs(f,paint,png);
  let body = paint(f),
    night = paint(f, { ambient: true });
  png(name + "/res/drawable-nodpi/preview", body, 480);
  png(name + "/previews/Active", body, 2160);
  png(name + "/previews/AOD", night, 2160);
  let sheet = rect(0, 0, 1000, 1000, 0, "#202124");
  Object.keys(f.palettes).forEach((label, k) => {
    sheet += move(
      10 + 500 * (k % 2),
      10 + 500 * Math.floor(k / 2),
      paint(f, { tone: k }),
    );
  });
  png(name + "/previews/Palettes", sheet, 2000, 1000, 1000);
  grid += move(10 + 500 * i, 10, body) + move(10 + 500 * i, 510, night);
}
png("Quartet", grid, 3200, 2000, 1000);
// Additional states for the editor and boundary-condition review.
const examples = {
  Daylight: [
    { time: [22, 18, 0], tone: 1 },
    { time: [14, 35, 0], plot: "points", tone: 3, calendar: "no" },
    {
      date: [2026, 6, 21],
      city: "p19",
      tone: 2,
      data: { TIMEZONE_OFFSET_MINUTES_DST: 120 },
    },
    { data: { TIMEZONE_ID: "Etc/UTC", TIMEZONE_OFFSET_MINUTES_DST: 0 } },
  ],
  Sling: [
    { time: [0, 0, 27] },
    { time: [6, 17, 43], tone: 1, bridge: "fine", reading: "battery" },
    {
      time: [7, 4, 23],
      tone: 2,
      bridge: "none",
      seconds: "off",
      scale: "hours",
      reading: "steps",
    },
    { time: [14, 49, 12], tone: 3, reading: "off", calendar: "no" },
  ],
  Folio: [
    { date: [2028, 3, 1], time: [0, 1, 4] },
    { date: [2027, 1, 1], tone: 1, track: "arc", markers: "rest" },
    {
      date: [2026, 12, 30],
      tone: 2,
      track: "off",
      window: "near",
      time: [22, 38, 0],
    },
    { date: [2026, 4, 29], tone: 3, markers: "none", time: [18, 57, 48] },
  ],
  Orbit: [
    { time: [0, 0, 36] },
    { time: [10, 9, 22], tone: 1, readings: "clock", seconds: "dot" },
    { time: [9, 45, 18], tone: 2, readings: "power" },
    {
      time: [7, 8, 4],
      tone: 3,
      readings: "empty",
      scale: "hours",
      seconds: "off",
      calendar: "off",
    },
  ],
};
for (const name of names) {
  const f = require("../" + name + "/face").make();
  let sheet = rect(0, 0, 1000, 1000, 0, "#202124");
  examples[name].forEach((p, k) => {
    sheet += move(
      10 + 500 * (k % 2),
      10 + 500 * Math.floor(k / 2),
      paint(f, p),
    );
  });
  png(name + "/previews/States", sheet, 2000, 1000, 1000);
}
