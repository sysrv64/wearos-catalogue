const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { layout, printed, draw } = require('./studio.cjs')
let worst = 0,
  extent = 0
for (let m = 0; m < 1440; m++) {
  let total = null
  for (let s of [0.1, 0.3, 0.45, 0.55, ...Array.from({ length: 60 }, (_, i) => i)]) {
    const { rows, sec } = layout(m * 60 + s)
    assert.equal(+rows[0].text, Math.floor(m / 60))
    assert.equal(+rows[1].text, m % 60)
    assert(Math.abs(sec - s) < 1e-8)
    if (s === 30) assert.equal(rows[0].h, rows[1].h)
    const area = rows.map((r) => printed(r, r.text, r.i)).reduce((x, y) => x + y)
    if (total === null) total = area
    worst = Math.max(worst, Math.abs(area - total))
    for (const r of rows) {
      const reach = Math.max(r.w + r.x - 240, 240 - r.x) + Math.max(0, (r.h - 160) / 49) * 16 + 1.5
      extent = Math.max(extent, Math.hypot(reach, 182.5))
      assert(r.gap > Math.max(0, (r.h - 160) / 49) * 16 + 4)
    }
  }
}
assert(worst < 0.02)
assert(extent < 240)
const n = 240,
  cv = createCanvas(n, n)
function imageAt(time, ambient = true) {
  draw(cv.getContext('2d'), n, { time, ambient })
  const frame = Buffer.from(cv.data())
  assert.equal(frame[3], 0)
  return frame
}
for (let m = 0; m < 1440; m++) {
  const a = imageAt(m * 60)
  assert(a.equals(imageAt(m * 60 + 59.9)))
  assert(!a.equals(imageAt(m * 60 + 60)))
}
for (const s of [0, 0.5, 5, 30, 59, 86399.75]) {
  const buf = imageAt(s, false)
  assert(!buf.equals(imageAt(s + 1, false)))
  assert(buf.equals(imageAt(s + 86400, false)))
}
console.log(
  'Passed 1,440 minute layouts, balanced rows, midnight and AOD. Maximum area variation in square design units',
  worst,
  'maximum radius',
  extent,
)
