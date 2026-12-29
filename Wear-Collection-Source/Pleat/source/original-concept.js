// Contour lines use each actual numeral's outline. Their displacement
// breathes with the minute. The sparkle rotates once every sixty seconds.
const { black, word, move, mix, turn, path, rad } = require("./draw");
const { fmt } = require("./core");
module.exports = function Pleat(h = 10, m = 9, s = 36) {
  let face = black;
  const pairs = [
    [fmt(h), 182, 156, 1, "#DFCCFF"],
    [fmt(m), 282, 322, -1, "#7980FF"],
  ];
  for (const [n, x, y, dir, col] of pairs) {
    for (let j = 16; j >= 1; j--) {
      const t = j / 16,
        dx = dir * t * (126 + 12 * Math.sin(rad(6 * s))),
        dy = 90 * t * t;
      const edge = mix("#050618", col, 0.7 * Math.pow(1 - t, 2.1));
      face += word(
        n,
        "solid",
        145,
        x + dx,
        y + dy,
        "#000000",
        246,
        0.06,
      ).replaceAll(
        'fill="#000000"',
        'fill="#000000" stroke="' +
          edge +
          '" stroke-width="20" stroke-linejoin="round"',
      );
    }
  }
  for (const [n, x, y, dir, col] of pairs)
    face += word(n, "solid", 145, x, y, col, 246, 0.06);
  const sparkle = path(
    "M0 -24 Q4 -4 24 0 Q4 4 0 24 Q-4 4 -24 0 Q-4 -4 0 -24Z",
    "#D4F87B",
  );
  face += move(368, 103, turn(s * 6, 0, 0, sparkle));
  return face;
};
