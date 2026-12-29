// Ink. All geometry, including the four figures, is drawn in a 480 unit square.
const { createCanvas, Path2D } = require('@napi-rs/canvas')
const { PI, sin, cos, max, min, floor, hypot, abs } = Math
const tau = 2 * PI
const mod = (a, b) => ((a % b) + b) % b
const two = (n) => String(n).padStart(2, '0')
const times = { Ink: 10 * 3600 + 8 * 60 + 36.95 }
const red = '#ff1928',
  paper = '#f5f6f8'
async function init() {}
function dot(c, x, y, r, col) {
  c.fillStyle = col
  c.beginPath()
  c.arc(x, y, r, 0, tau)
  c.fill()
}
function segment(c, x, y, u, v, w, col) {
  c.beginPath()
  c.moveTo(x, y)
  c.lineTo(u, v)
  c.strokeStyle = col
  c.lineWidth = w
  c.stroke()
}
// A glyph is a pen centreline. A pair is a straight segment. Six coordinates are a cubic.
const one = [
  [177, 62],
  [204, 44],
  [204, 145],
]
const twoPath = [
  [234, 74],
  [234, 55, 248, 44, 267, 44],
  [287, 44, 300, 55, 300, 72],
  [300, 87, 292, 94, 276, 106],
  [235, 137],
  [309, 137],
]
const three = [
  [351, 196],
  [417, 196],
  [377, 236],
  [386, 236],
  [408, 236, 420, 245, 420, 263],
  [420, 281, 406, 292, 385, 292],
  [364, 292, 351, 282, 350, 265],
]
const six = [
  [272, 363],
  [267, 351, 257, 345, 243, 345],
  [215, 345, 203, 367, 203, 399],
  [203, 428, 216, 442, 240, 442],
  [261, 442, 276, 429, 276, 411],
  [276, 393, 262, 380, 242, 380],
  [222, 380, 210, 391, 203.6, 404],
]
function move(path, dx, dy) {
  return path.map((arr) => arr.map((v, k) => v + (k % 2 ? dy : dx)))
}
function invert(path) {
  return path.map((arr) => arr.map((v) => 480 - v))
}
const digits = [
  [move(one, 0, 0), move(twoPath, 0, -1)],
  [move(three, 9, -4)],
  [move(six, 0, -7)],
  [move(invert(six), -153, 154)],
]
function flatten(path) {
  const result = [path[0]]
  for (let i = 1; i < path.length; i++) {
    const a = result.at(-1),
      v = path[i]
    if (v.length === 2) {
      result.push(v)
      continue
    }
    for (let j = 1; j <= 64; j++) {
      const t = j / 64,
        s = 1 - t
      result.push(
        [0, 1].map(
          (k) =>
            s * s * s * a[k] + 3 * s * s * t * v[k] + 3 * s * t * t * v[k + 2] + t * t * t * v[k + 4],
        ),
      )
    }
  }
  return result
}
function measure(digit) {
  let len = 0
  const strokes = digit.map((p) => {
    const pts = flatten(p),
      start = len
    const lines = []
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = pts[i - 1],
        [u, v] = pts[i],
        size = hypot(u - x, v - y)
      if (size < 1e-6) continue
      lines.push({ x, y, u, v, start: len, stop: len + size, size })
      len += size
    }
    return { pts, start, stop: len, lines }
  })
  return { strokes, len }
}
const letters = digits.map(measure)
function stroke(c, g, w, col, f = 1, from = 0) {
  if (f <= 0) return
  c.beginPath()
  const cutoff = g.len * f
  for (const s of g.strokes) {
    if (cutoff <= s.start) break
    if (from * g.len >= s.stop) continue
    let drawing = false
    for (const a of s.lines) {
      if (a.stop <= from * g.len) continue
      if (!drawing) {
        const k = max(0, (from * g.len - a.start) / a.size)
        c.moveTo(a.x + k * (a.u - a.x), a.y + k * (a.v - a.y))
        drawing = true
      }
      if (cutoff >= a.stop) c.lineTo(a.u, a.v)
      else {
        const t = (cutoff - a.start) / a.size
        c.lineTo(a.x + t * (a.u - a.x), a.y + t * (a.v - a.y))
        break
      }
    }
  }
  c.lineWidth = w
  c.strokeStyle = col
  c.stroke()
}
function tip(g, f) {
  const d = g.len * f
  for (const s of g.strokes)
    for (const a of s.lines)
      if (a.stop >= d) {
        const dx = (a.u - a.x) / a.size,
          dy = (a.v - a.y) / a.size
        return { x: a.x + dx * (d - a.start), y: a.y + dy * (d - a.start), dx, dy }
      }
}
function pen(time) {
  const sec = mod(time, 60)
  const index = floor(sec / 15)
  const f = sec / 15 - index
  const erase = mod(time, 120) >= 60
  return { index, f, erase, point: tip(letters[index], f) }
}
function numerals(c, time, ambient) {
  const { index, f, erase } = pen(time)
  const w = 20
  c.lineCap = 'butt'
  c.lineJoin = 'round'
  for (let i = 0; i < 4; i++) {
    const glyph = letters[i]
    const color = ambient ? '#63676e' : '#b2b4b9'
    const gutter = ambient ? 1.7 : 2
    const progress = i < index ? 1 : i > index ? 0 : f
    stroke(c, glyph, w, color)
    stroke(c, glyph, w - 2 * gutter, '#000')
    if (!ambient) {
      if (erase) stroke(c, glyph, w, paper, 1, progress)
      else stroke(c, glyph, w, paper, progress)
    }
    for (const s of glyph.strokes)
      for (const a of [s.lines[0], s.lines.at(-1)]) {
        const start = a === s.lines[0]
        if (i > 1 && !start) continue
        const x = start ? a.x : a.u,
          y = start ? a.y : a.v
        const dx = (a.u - a.x) / a.size,
          dy = (a.v - a.y) / a.size
        const filled = !ambient && erase !== (start ? a.start : a.stop - 0.00001) < progress * glyph.len
        segment(
          c,
          x - (dy * w) / 2,
          y + (dx * w) / 2,
          x + (dy * w) / 2,
          y - (dx * w) / 2,
          gutter,
          filled ? paper : color,
        )
      }
  }
  if (!ambient) {
    const g = letters[index]
    const at = g.strokes.find((a) => a.stop >= f * g.len)
    stroke(
      c,
      g,
      w + 0.4,
      red,
      min(at.stop / g.len, f + 4.9 / g.len),
      max(at.start / g.len, f - 4.9 / g.len),
    )
  }
}
function hands(c, time, aod) {
  for (const h of [false, true]) {
    const t = (tau * time) / (h ? 43200 : 3600)
    c.save()
    c.translate(240, 240)
    c.rotate(t)
    const length = h ? 132 : 204,
      wide = h ? 16 : 10
    c.beginPath()
    const r = wide * 0.5
    c.moveTo(-r, 0)
    c.lineTo(-r * 0.79, -length + 4)
    c.quadraticCurveTo(-r * 0.79, -length, -r * 0.79 + 3, -length)
    c.lineTo(r * 0.79 - 3, -length)
    c.quadraticCurveTo(r * 0.79, -length, r * 0.79, -length + 4)
    c.lineTo(r, 0)
    c.closePath()
    c.lineWidth = 6
    c.strokeStyle = '#000'
    c.stroke()
    c.fillStyle = h ? (aod ? '#dc3033' : red) : aod ? '#d6dade' : '#fff'
    c.fill()
    c.restore()
  }
  dot(c, 240, 240, 10, '#fff')
  dot(c, 240, 240, 5, '#000')
}
function draw(c, n, state = {}) {
  let { time = times.Ink, ambient = false, video = false } = state
  time = mod(time, 86400)
  if (ambient) time = 60 * floor(time / 60)
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#141414'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  dot(c, 240, 240, 240, '#000')
  c.clip()
  c.save()
  c.translate(240, 240)
  c.scale(0.944, 0.944)
  c.translate(-240, -240)
  numerals(c, time, ambient)
  c.restore()
  if (state.reveal)
    for (let i = 0; i < 60; i++) {
      const a = (i * tau) / 60,
        dx = sin(a),
        dy = -cos(a)
      const r = i % 5 ? 226 : 220
      segment(
        c,
        240 + r * dx,
        240 + r * dy,
        240 + 233 * dx,
        240 + 233 * dy,
        i % 5 ? 2 : 3,
        i % 5 ? '#929699' : '#ffffff',
      )
    }
  hands(c, time, ambient)
  c.restore()
}
function story(face, t) {
  return { time: 10 * 3600 + 8 * 60 + t * 8, video: true }
}
module.exports = { times, draw, story, init, pen, letters }

// The native port consumes the original geometry rather than reconstructing glyphs.
module.exports.stroke=stroke
module.exports.segment=segment
