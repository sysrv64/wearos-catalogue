const {
  seq,
  move,
  group,
  turn,
  rect,
  dot,
  path,
  type,
  arc,
} = require("./shapes");
const { Resvg } = require("@resvg/resvg-js"),
  fs = require("fs");
const run = (n, f) => seq(n).map(f).join("");
const stroke = (d, c, w) =>
  path(
    d,
    "none",
    'stroke="' +
      c +
      '" stroke-width="' +
      w +
      '" stroke-linecap="round" stroke-linejoin="round"',
  );
const fmt = (n) => String(n).padStart(2, "0");
const render = (src, file, size = 600, w = 480, h = 480) =>
  fs.writeFileSync(
    file + ".png",
    new Resvg(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
        w +
        " " +
        h +
        '" width="' +
        w +
        '" height="' +
        h +
        '">' +
        src +
        "</svg>",
      { fitTo: { mode: "width", value: size } },
    )
      .render()
      .asPng(),
  );
const black = dot(240, 240, 240, "#000");
const mix = (a, b, f) =>
  "#" +
  [1, 3, 5]
    .map((k) =>
      Math.round(
        parseInt(a.slice(k, k + 2), 16) * (1 - f) +
          parseInt(b.slice(k, k + 2), 16) * f,
      )
        .toString(16)
        .padStart(2, "0"),
    )
    .join("");
const tint = (c, f) => mix("#000000", c, f);
module.exports = { run, stroke, fmt, render, black, mix, tint };
