// A petal turns apricot on its hour. The rotating wave follows the seconds.
const {
  black,
  run,
  pos,
  dot,
  turn,
  move,
  mix,
  path,
  word,
  line,
  rad,
} = require("./draw");
module.exports = function Floret(h = 10, m = 11, s = 8) {
  let face = black;

  const minute = m * 6;
  face += run(60, (i) =>
    dot(...pos(i * 6, 220), i % 5 ? 1.95 : 3, i % 5 ? "#CDAFBE" : "#FFF2F4"),
  );
  face += run(12, (i) => {
    const active = i == h % 12;
    const phase = (1 + Math.cos(rad(i * 30 - s * 6))) / 2;
    const length = active ? 208 : 154 + 43 * phase;
    const w = active ? 31 : 21 + 7 * phase;
    const y = 240 - length;
    const d =
      "M240 227 C" +
      [240 - w * 0.29, 179, 240 - w, y + length * 0.43, 240 - w, y + 1.35 * w] +
      " C" +
      [240 - w, y - 0.45 * w, 240 + w, y - 0.45 * w, 240 + w, y + 1.35 * w] +
      " C" +
      [240 + w, y + length * 0.43, 240 + w * 0.29, 179, 240, 227] +
      "Z";
    return turn(
      i * 30,
      240,
      240,
      path(
        d,
        active ? "#FFAC5E" : mix("#541035", "#FF4F95", Math.pow(phase, 1.48)),
      ),
    );
  });
  face += word(
    h % 12 || 12,
    "solid",
    24,
    ...pos(30 * (h % 12), 161),
    "#29110A",
    44,
  );
  if (Math.abs(((minute - 30 * (h % 12) + 540) % 360) - 180) < 13) {
    face +=
      line([240, 240], pos(minute, 133), "#FFF5F4", 7) +
      line(pos(minute, 188), pos(minute, 214), "#FFF5F4", 7);
  } else face += line([240, 240], pos(minute, 214), "#FFF5F4", 7);
  face += dot(240, 240, 16, "black") + dot(240, 240, 10.5, "#FFF281");
  return face;
};
