// The eyes follow the second bead as it glides across the tail.
const {
  black,
  run,
  word,
  move,
  group,
  path,
  dot,
  stroke,
  rad,
  fmt,
} = require("./draw");
module.exports = function Peek(h = 10, m = 9, s = 21) {
  const lilac = "#D4B4FF",
    eye = "#C5F875",
    rose = "#FFA0C3",
    ink = "#000000";
  const swing = Math.sin(rad(6 * s));
  let face = black;
  for (const side of [-1, 1]) {
    const part =
      path("M63 79 Q95 36 108 52 Q119 64 124 102 Q97 83 63 79Z", "#B493EE") +
      path("M33 168 C44 118 105 101 129 152 C119 185 69 198 33 168Z", eye) +
      move(
        80 + side * (5 + swing * 7),
        154,
        path("M0 -34 C-21 -20 -22 15 0 34 C20 14 20 -17 0 -34Z", ink),
      ) +
      stroke(
        "M145 176 Q171 162 194 162 M148 188 Q173 184 199 189 M147 200 Q170 202 191 212",
        "#B795DD",
        3.4,
      );
    const paw = move(
      108,
      227,
      path(
        "M-33 7C-35 -25 -9 -31 9 -27 Q34 -23 34 4 Q34 20 16 17 Q5 25 -9 18 Q-31 21 -33 7Z",
        lilac,
      ) + stroke("M-11 18 Q-13 11 -10 3 M12 19 Q16 10 13 3", ink, 3.6),
    );
    face += move(240, 0, group("scale(" + side + " 1)", part + paw));
  }
  face += path(
    "M228 185 Q224 179 231 178 Q240 176 249 178 Q256 179 252 185 L243 195 Q240 198 237 195Z",
    rose,
  );
  face +=
    word(fmt(h), "solid", 100, 133, 302, lilac, 173, 0.06) +
    word(fmt(m), "solid", 100, 347, 302, lilac, 173, 0.06);
  face += dot(240, 285, 12, lilac) + dot(240, 321, 12, lilac);
  const x = 296 + 64 * swing,
    y = 388 + 14 * Math.cos(rad(s * 6));
  face += path(
    "M142 432 C97 429 96 371 165 371 C221 371 " +
      (x - 43) +
      " 425 " +
      x +
      " " +
      y +
      " L" +
      (x - 2) +
      " " +
      (y + 11) +
      " C" +
      (x - 40) +
      " 439 203 396 164 396 Q120 394 142 432Z",
    "#AB8AEB",
  );
  face += dot(x, y, 20, "black") + dot(x, y, 15, rose);
  return face;
};
