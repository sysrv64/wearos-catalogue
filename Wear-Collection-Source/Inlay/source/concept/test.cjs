const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { layout, draw, story } = require('./studio.cjs')
const letters = require('./letters.json')
const cv = createCanvas(160, 160),
  c = cv.getContext('2d')
let m = 0
for (let j = 0; j < 1440; j++) {
  const { boxes, at, date, digits } = layout(j)
  assert.equal(Number(digits.substring(0, 2)), Math.floor(j / 60))
  assert.equal(Number(digits.substring(2)), j % 60)
  assert.equal(boxes.map((a) => a.d).join(''), digits)
  if (at === -1) assert(!/[0689]/.test(digits))
  else assert('0689'.includes(digits[at]))
  assert(Math.hypot(date.x - 240, date.y - 240) + date.r * 1.07 < 232)
  for (let { x, y, w, h, a, d } of boxes) {
    const [path, [l, b, r, u]] = letters.main[d]
    const pts = path.match(/-?\d*\.?\d+(e-?\d+)?/g).map(Number)
    for (let i = 0; i < pts.length; i += 2) {
      const X = ((pts[i] - (r + l) / 2) * w) / (r - l),
        Y = (-(pts[i + 1] - (u + b) / 2) * h) / (u - b)
      m = Math.max(
        m,
        Math.hypot(
          x - 240 + X * Math.cos(a) - Y * Math.sin(a),
          y - 240 + X * Math.sin(a) + Y * Math.cos(a),
        ),
      )
    }
  }
  draw(c, 160, { time: 60 * j + 0.228, date: new Date(2026, 11, 1 + (j % 31)) })
}
assert(m < 231)
for (const [minute, host] of [
  [609, 2],
  [610, 3],
  [611, 1],
  [671, -1],
  [676, 3],
  [678, 3],
  [679, 3],
  [0, 3],
]) {
  assert.equal(layout(minute).at, host)
  draw(c, 160, { time: minute * 60, ambient: true })
  const saved = Buffer.from(cv.data())
  draw(c, 160, { time: minute * 60 + 59.97, ambient: true })
  assert(saved.equals(cv.data()))
}
for (let j = 0; j < 900; j += 10) draw(c, 160, story('Inlay', j / 60))
console.log(
  '1,440 layouts, transitions, date anchors and ambient invariance passed. Maximum control-point radius',
  m.toFixed(2),
)
