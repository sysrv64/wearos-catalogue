// Poise — four changing outlines on a 480-unit black field.
const digits = require('./digits.json')
const { min, max, floor, PI } = Math
const two = (n) => String(n).padStart(2, '0')
const mod = (n, d) => ((n % d) + d) % d
const mix = (a, b, t) => a + (b - a) * t
const red = '#ff1931',
  white = '#f6f7f9'
const times = { Poise: 10 * 3600 + 48 * 60 + 5.35 }
async function init() {}
function glyph(c, ch, x, y, w, h, index, fill, stroke = 0) {
  const glyph = digits[+ch],
    k = min(14, floor(index)),
    t = index - k
  const a = glyph.m[k].points,
    b = glyph.m[k + 1].points
  let at = 0
  function next() {
    let i = at++
    return mix(a[i], b[i], t)
  }
  const X = () => x + next() * w,
    Y = () => y + next() * h
  c.beginPath()
  for (const cmd of glyph.cmd)
    switch (cmd) {
      case 'M':
        c.moveTo(X(), Y())
        break
      case 'L':
        c.lineTo(X(), Y())
        break
      case 'Q':
        c.quadraticCurveTo(X(), Y(), X(), Y())
        break
      case 'Z':
        c.closePath()
        break
    }
  if (stroke) {
    c.strokeStyle = fill
    c.lineWidth = stroke
    c.lineJoin = 'round'
    c.stroke()
  } else {
    c.fillStyle = fill
    c.fill()
  }
}
const widths = [1, 0.61, 0.955, 0.98, 1.036, 0.945, 0.985, 0.935, 1, 0.985]
function geometry(text, f) {
  const h = mix(111, 209, f)
  const gap = mix(12, 13, f) + 14 * max(0, f * 2 - 1)
  const w = mix(92, 117, f)
  const sizes = [...text].map((ch) => widths[ch] * w)
  return { h, sizes, gap, w: sizes[0] + sizes[1] + gap }
}
// Normalized filled area of a numeral interpolated between two masters.
// The area is quadratic in the interpolation parameter, so three samples
// are sufficient. A font-weight step alone does not conserve area.
function ink(ch, index) {
  const k = min(14, floor(index)),
    u = index - k,
    masters = digits[+ch].m
  const a = masters[k].area,
    b = masters[k + 1].area,
    m = masters[k].mid
  return mix(a, b, u) + 4 * u * (1 - u) * (m - (a + b) * 0.5)
}
function printed(g, text, index) {
  return g.h * (g.sizes[0] * ink(text[0], index) + g.sizes[1] * ink(text[1], index))
}
function area(text, f, index) {
  return printed(geometry(text, f), text, index)
}
function row(text, f, power, isTop) {
  const g = geometry(text, f)
  const target = area(text, 0, 2) + power * f
  let low = 0,
    high = 15
  for (let n = 0; n < 22; n++) {
    const mid = (low + high) * 0.5
    if (printed(g, text, mid) < target) low = mid
    else high = mid
  }
  const i = (low + high) * 0.5
  const x = 240 - g.w / 2 + (isTop ? -1 : 1) * (137 - g.w / 2) * 0.94
  const y = isTop ? 59 : 421 - g.h
  return { ...g, x, y, text, top: isTop, i, target }
}
function phase(time) {
  const s = mod(time, 60)
  if (s < 0.55) {
    const t = s / 0.55
    return mix(1, s / 60, t * t * (3 - 2 * t))
  }
  return s / 60
}
function layout(time, ambient = false) {
  const hours = two(floor(mod(time, 86400) / 3600)),
    minutes = two(floor(mod(time, 3600) / 60))
  const f = ambient ? 0.5 : phase(time)
  const power = min(...[hours, minutes].map((t) => area(t, 1, 14) - area(t, 0, 2)))
  return { rows: [row(hours, 1 - f, power, true), row(minutes, f, power, false)], f, sec: mod(time, 60) }
}
function renderRow(c, r, ambient) {
  let x = r.x
  const w = (r.h - 160) / 49
  if (!ambient && w > 0) {
    c.save()
    c.globalAlpha = min(1, w * 2.0)
    for (let k = 2; k >= 1; k--) {
      let at = x + (r.top ? -1 : 1) * 8 * w * k
      for (let j = 0; j < 2; j++) {
        const ch = r.text[j],
          col = ch === '1' && r.top ? red : white
        glyph(c, ch, at, r.y, r.sizes[j], r.h, r.i, '#000')
        glyph(c, ch, at, r.y, r.sizes[j], r.h, r.i, col, 1.9)
        at += r.sizes[j] + r.gap
      }
    }
    c.restore()
  }
  for (let j = 0; j < 2; j++) {
    const ch = r.text[j]
    const color = ch === '1' && r.top ? (ambient ? '#df2638' : red) : ambient ? '#babec2' : white
    if (!ambient && w > 0) glyph(c, ch, x, r.y, r.sizes[j], r.h, r.i, '#000', min(w * 9, 6))
    glyph(c, ch, x, r.y, r.sizes[j], r.h, r.i, color, ambient ? 2.9 : 0)
    x += r.sizes[j] + r.gap
  }
}
function tiny(c, sec, x, y) {
  const txt = two(floor(sec))
  const w = txt[0] === '1' ? 10 : 16,
    u = txt[1] === '1' ? 10 : 16
  const l = x - (w + u + 3) / 2
  glyph(c, txt[0], l, y - 11, w, 22, 10, red)
  glyph(c, txt[1], l + w + 3, y - 11, u, 22, 10, red)
}
function draw(c, n, state = {}) {
  const { time = times.Poise, ambient = false, video = false } = state
  const { rows, f, sec } = layout(time, ambient)
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#131416'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, PI * 2)
  c.clip()
  c.fillStyle = '#000'
  c.fillRect(0, 0, 480, 480)
  for (const r of rows) renderRow(c, r, ambient)
  if (!ambient) {
    let y = rows[0].y + rows[0].h + 21,
      x = mix(131, 349, f)
    function rule(a, b, col) {
      if (b - a <= 0) return
      c.fillStyle = col
      c.fillRect(a, y - 1, b - a, 2)
    }
    rule(103, x - 25, red)
    rule(x + 25, 377, '#606266')
    tiny(c, sec, x, y)
  }
  c.restore()
}
// Ease into real time before the minute springs back.
function story(face, t) {
  const u = min(1, t / 11)
  return { time: 10 * 3600 + 48 * 60 + 3 + t + 45.5 * u * u * (3 - 2 * u), video: true }
}
module.exports = { draw, times, init, story, layout, printed }
