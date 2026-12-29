const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const { fmt, iconSVG } = require("./face");
const { Resvg } = require("@resvg/resvg-js");
const {liveXML,writeIcons}=require("./data-panel");
const esc = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll(">", "&gt;")
    .replaceAll("<", "&lt;");
const attr = (obj) =>
  Object.entries(obj)
    .map(([k, v]) => " " + k + '="' + esc(v) + '"')
    .join("");
const tag = (k, p = {}, s = "") =>
  "<" + k + attr(p) + (s ? ">" + s + "</" + k + ">" : "/>");
const box = (x = 0, y = 0, width = 480, height = 480) => ({
  x,
  y,
  width,
  height,
});
const tr = (target, value) => tag("Transform", { target, value });
const diff = (x, n) => (typeof x === "number" ? x - n : "(" + x + ") - " + n);
const paint = (color, w) =>
  w
    ? tag("Stroke", { color, thickness: w, cap: "ROUND" })
    : tag("Fill", { color });
function shape(name, props, child) {
  let ts = "";
  for (const k of Object.keys(props))
    if (typeof props[k] === "string") {
      ts += tr(k, props[k]);
      props[k] = 0;
    }
  return tag(name, props, child + ts);
}
function emit(d) {
  let moves = "";
  const pos = (x, y, w, h) => {
    const b = box(0, 0, w, h);
    for (const [k, v, n] of [
      ["x", x, w / 2],
      ["y", y, h / 2],
    ]) {
      if (typeof v === "number") b[k] = Math.round(v - n);
      else moves += tr(k, diff(v, n));
    }
    return b;
  };
  if (d.kind === "text") {
    const h = 2 * Math.ceil(d.size * 1.03 + 3),
      b = pos(d.x, d.y, d.w, h);
    if (d.nativeTimeFormat) {
      // TimeText has no autosizing; only opt in for the fixed-size, audited
      // clock numerals that fit their original box at every supported time.
      if (moves || !["hh", "mm", "hh:mm"].includes(d.nativeTimeFormat))
        throw Error("Native clock text requires a fixed audited layout");
      const font = tag("Font", {
        family: "q_" + d.font,
        size: Math.round(((d.size * 2000) / 1432) * 100) / 100,
        color: d.c,
      });
      return tag("DigitalClock", box(), tag("TimeText", {
        ...b, alpha: d.alpha, format: d.nativeTimeFormat,
        hourFormat: "SYNC_TO_DEVICE", align: "CENTER",
      }, font));
    }
    const parts = Array.isArray(d.str) ? d.str : [d.str];
    const content = tag(
      "Template",
      {},
      parts.map(() => "%s").join(parts[1] === "[DAY]" ? " " : ":") +
        parts.map((expression) => tag("Parameter", { expression })).join(""),
    );
    const font = tag(
      "Font",
      {
        family: "q_" + d.font,
        size: Math.round(((d.size * 2000) / 1432) * 100) / 100,
        color: d.c,
      },
      content,
    );
    return tag(
      "PartText",
      { ...b, alpha: d.alpha },
      moves +
        tag("Text", { align: "CENTER", maxLines: 1, isAutoSize: "TRUE" }, font),
    );
  }
  if (d.kind === "icon") {
    const b = pos(d.x, d.y, d.size, d.size);
    return tag(
      "PartImage",
      { ...b, tintColor: d.c },
      moves + tag("Image", { resource: d.id }),
    );
  }
  let item;
  if (d.kind === "line")
    item = shape(
      "Line",
      { startX: d.x, startY: d.y, endX: d.x2, endY: d.y2 },
      paint(d.c, d.w),
    );
  if (d.kind === "circle")
    item = shape(
      "Ellipse",
      { x: diff(d.x, d.r), y: diff(d.y, d.r), width: 2 * d.r, height: 2 * d.r },
      paint(d.c, d.stroke),
    );
  if (d.kind === "pill")
    item = shape(
      "RoundRectangle",
      {
        x: diff(d.x, d.w / 2),
        y: diff(d.y, d.h / 2),
        width: d.w,
        height: d.h,
        cornerRadiusX: d.h / 2,
        cornerRadiusY: d.h / 2,
      },
      paint(d.c),
    );
  if (!item) throw Error(d.kind);
  return tag("PartDraw", { ...box(), alpha: d.alpha }, item);
}
function mode(face, ambient) {
  let groups = [],
    current;
  for (let d of face.layers.filter(
    (x) => x.mode === (ambient ? "ambient" : "active"),
  )) {
    if (!current || current.cond !== d.cond) {
      current = { cond: d.cond, parts: "" };
      groups.push(current);
    }
    current.parts += emit(d);
  }
  let s = groups
    .map(({ cond, parts }) =>
      !cond
        ? parts
        : tag(
            "Condition",
            {},
            tag(
              "Expressions",
              {},
              tag("Expression", { name: "show" }, esc(cond)),
            ) + tag("Compare", { expression: "show" }, parts),
          ),
    )
    .join("");
  return tag(
    "Group",
    {
      name: ambient ? "Ambient" : "Active",
      ...box(),
      alpha: ambient ? 0 : 255,
      ...(!ambient && face.dataInset ? {pivotX:0.5,pivotY:0.5} : {}),
    },
    tag("Localization", { locales: "en_US", calendar: "GREGORIAN" }) +
      tag("Variant", {
        mode: "AMBIENT",
        target: "alpha",
        value: ambient ? 255 : 0,
        duration: 0.4,
        interpolation: "EASE_IN_OUT",
      }) +
      (!ambient && face.dataInset ? tr("scaleX",'[CONFIGURATION.data_panel] == "original" ? 1 : '+face.dataInset.scale) +
        tr("scaleY",'[CONFIGURATION.data_panel] == "original" ? 1 : '+face.dataInset.scale) +
        tr("y",'[CONFIGURATION.data_panel] == "original" ? 0 : '+face.dataInset.dy) : "") + s,
  );
}
function xml(face) {
  const dir = face.name + "/res/";
  let strings = { app_name: face.name, palette: "Palette" };
  if(face.dataPanel) strings.live_data_source="Live data source";
  const themes = Object.entries(face.palettes)
    .map(([label, colors], i) => {
      strings["tone_" + i] = label;
      return tag("ColorOption", {
        id: "c" + i,
        displayName: "tone_" + i,
        colors: colors.join(" "),
      });
    })
    .join("");
  let settings = tag(
    "ColorConfiguration",
    { id: "palette", displayName: "palette", defaultValue: "c0" },
    themes,
  );
  for (const [id, { label, choices, first }] of Object.entries(face.settings)) {
    strings[id] = label;
    let options = Object.entries(choices)
      .map(([key, text]) => {
        strings[id + "_" + key] = text;
        return tag("ListOption", { id: key, displayName: id + "_" + key });
      })
      .join("");
    settings += tag(
      "ListConfiguration",
      { id, displayName: id, defaultValue: first },
      options,
    );
  }
  const meta =
    tag("Metadata", { key: "CLOCK_TYPE", value: face.kind }) +
    tag("Metadata", {
      key: "PREVIEW_TIME",
      value: face.preview.map(fmt).join(":"),
    });
  // A non-cyclic chain of float attributes on the black background. These
  // visible elements stay mounted in both modes so References never go stale.
  const refs = Object.entries(face.vars)
    .map(([name, value]) =>
      tag(
        "Line",
        { startX: 0, startY: 239, endX: 240, endY: 241 },
        paint("#000000", 1) +
          tr("startX", value) +
          tag("Reference", { name, source: "startX", defaultValue: 0 }),
      ),
    )
    .join("");
  const scene =
    (refs ? tag("PartDraw", box(), refs) : "") +
    mode(face, false) +
    mode(face, true) + liveXML(face,tag,esc);
  const root = tag(
    "WatchFace",
    { width: 480, height: 480 },
    meta +
      tag("UserConfigurations", {}, settings) +
      tag("Scene", { backgroundColor: "#000000" }, scene),
  );
  const pretty = (body) =>
    execFileSync(
      "python3",
      [
        "-c",
        'import sys,xml.etree.ElementTree as E;sys.path.insert(0,sys.argv[1]);from normalize_wff import normalize_tree;root=E.parse(sys.stdin);normalize_tree(root.getroot()) if root.getroot().tag=="WatchFace" else None;E.indent(root,space="  ");root.write(sys.stdout,encoding="unicode")',
        __dirname,
      ],
      { input: body, maxBuffer: 5000000 },
    );
  fs.writeFileSync(
    dir + "raw/watchface.xml",
    pretty(root)
      .toString()
      .replace(/<Template>[^]*?<\/Template>/g, (t) =>
        t.replace(/>\s+</g, "><"),
      ),
  );
  fs.writeFileSync(
    dir + "values/strings.xml",
    pretty(
      tag(
        "resources",
        {},
        Object.entries(strings)
          .map(([name, text]) => tag("string", { name }, esc(text)))
          .join(""),
      ),
    ),
  );
  if (face.dataPanel) writeIcons(dir);
  for (const id of new Set(
    face.layers.filter((d) => d.kind === "icon").map((d) => d.id),
  )) {
    const src =
      '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 40 40">' +
      iconSVG(id, "#FFFFFF") +
      "</svg>";
    fs.writeFileSync(
      dir + "drawable-nodpi/" + id + ".png",
      new Resvg(src).render().asPng(),
    );
  }
}
module.exports = { xml };
