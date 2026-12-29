// The scale moves below a fixed pointer. Five equal steps per numbered gap.
const { black, run, rect, word, turn, path, fmt, rad, mix } = require("./draw");
module.exports = function Vernier(
  h = 10,
  m = 20,
  s = 0,
  day = "SAT",
  date = 26,
) {
  const mint = "#A8FFCD";
  let face =
    black +
    word(day, "lower", 21, 217, 59, "#D2FCDC", 62) +
    word(date, "lower", 21, 278, 59, "#D2FCDC", 39);
  face += word(fmt(h), "dial", 186, 240, 193, mint, 299, 0.054);
  const center = 103,
    step = 3.18;
  for (let i = -15; i <= 15; i++) {
    const major = i % 5 === 0,
      a = -i * step,
      alpha = Math.pow(Math.abs(i) / 16, 2);
    const c = mix("#A9FFD4", "#32684C", alpha);
    const tick = rect(
      240 - (major ? 2.8 : 1.85),
      center + 245 - (major ? 23 : 13),
      major ? 5.6 : 3.7,
      major ? 23 : 13,
      2,
      c,
    );
    face += turn(a, 240, center, tick);
    if (major && i !== 0 && Math.abs(i) < 15) {
      const number = fmt((m + i + 60) % 60);
      face += turn(
        a,
        240,
        center,
        word(number, "lower", 23, 240, center + 284, c, 44),
      );
    }
  }
  face += path(
    "M229 301 Q228 298 232 298H248 Q252 298 251 301L242 317 Q240 320 238 317Z",
    "#FFE765",
  );
  face +=
    rect(197, 366, 86, 58, 29, mint) +
    word(fmt(m), "solid", 32, 240, 395, "#053820", 66);
  return face;
};
