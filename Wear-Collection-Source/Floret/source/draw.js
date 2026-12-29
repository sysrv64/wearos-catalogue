const { dot, rect, move, path, group, turn, type } = require("./shapes");
const { stroke, fmt, black, run, mix, tint } = require("./core");
const glyphs = require("./outlines.json");
const rad = (a) => (Math.PI * a) / 180;
const pos = (a, r) => [240 + Math.sin(rad(a)) * r, 240 - Math.cos(rad(a)) * r];
const line = (pt, end, c, w) => stroke("M" + pt + " L" + end, c, w);
function word(s, style, h, x, y, c, maxWidth, spacing = 0.07) {
  const pairs = [...String(s)].map((k) => glyphs[style][k]);
  const total =
    pairs.reduce((u, [p, [l, b, r, t]]) => u + r - l, 0) +
    (pairs.length - 1) * spacing * 1432;
  const sx = Math.min(h / 1432, maxWidth / total),
    sy = h / 1432;
  let at = x - (total * sx) / 2;
  return pairs
    .map(([p, [l, b, r, t]]) => {
      const g = move(
        at - l * sx,
        y + h / 2,
        group("scale(" + sx + " " + -sy + ")", path(p, c)),
      );
      at += sx * (r - l + spacing * 1432);
      return g;
    })
    .join("");
}
module.exports = {
  dot,
  rect,
  move,
  path,
  group,
  turn,
  type,
  stroke,
  fmt,
  black,
  run,
  mix,
  tint,
  rad,
  pos,
  line,
  word,
};
