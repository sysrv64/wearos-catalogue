const seq = (n) => Array.from({ length: n }, (_, i) => i);
const group = (t, s) => '<g transform="' + t + '">' + s + "</g>";
const move = (x, y, s) => group("translate(" + x + " " + y + ")", s);
const turn = (a, x, y, s) => group("rotate(" + a + " " + x + " " + y + ")", s);
const path = (d, c, attr = "") =>
  '<path d="' + d + '" fill="' + c + '" ' + attr + "/>";
const dot = (x, y, r, c) =>
  '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + c + '"/>';
const rect = (x, y, w, h, r, c) =>
  '<rect x="' +
  x +
  '" y="' +
  y +
  '" width="' +
  w +
  '" height="' +
  h +
  '" rx="' +
  r +
  '" fill="' +
  c +
  '"/>';
const outlines = require("./outlines.json");
function type(str, style, cap, x, y, c, spacing = 0.08, align = "center") {
  const chars = [...String(str)],
    k = cap / 1432;
  let width = 0,
    paths = "";
  for (const [i, ch] of chars.entries()) {
    const [d, [l, b, r, t]] = outlines[style][ch];
    if (i)
      width +=
        cap * (spacing + (ch === "1" || chars[i - 1] === "1" ? 0.023 : 0));
    paths += group(
      "translate(" + (width - l * k) + " 0) scale(" + k + " " + -k + ")",
      path(d, c),
    );
    width += (r - l) * k;
  }
  return move(
    x - (align === "center" ? width / 2 : align === "right" ? width : 0),
    y + cap / 2,
    paths,
  );
}
function arc(x, y, r, a, b, c, w) {
  const at = (v) =>
    [
      x + r * Math.sin((v * Math.PI) / 180),
      y - r * Math.cos((v * Math.PI) / 180),
    ].join(" ");
  return path(
    "M" +
      at(a) +
      "A" +
      r +
      " " +
      r +
      " 0 " +
      (b - a > 180 ? 1 : 0) +
      " 1 " +
      at(b),
    "none",
    'stroke="' + c + '" stroke-width="' + w + '" stroke-linecap="round"',
  );
}
module.exports = { seq, move, group, turn, rect, dot, path, type, arc };
