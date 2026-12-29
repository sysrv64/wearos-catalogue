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
module.exports = { seq, group, move, turn, path, dot, rect };
