const { createCanvas } = require('@napi-rs/canvas')
const assert = require('node:assert/strict')
const { draw, drive, joint, dateSlot, spine, times } = require('./studio.cjs')

// Bound the calendar with a rectangle and test lateral clearance from each
// padded hand strip when its forward ray points toward the calendar.
let minGap = Infinity
for (let t = 0; t < 43200; t++) {
  const [x, y] = dateSlot(t)
  const { m, h, open } = joint(t)
  for (const [a, r] of [[m, 13], [h + 0.18 * open, 28], [h - 0.18 * open, 28]]) {
    if (x * Math.sin(a) - y * Math.cos(a) <= 0) continue
    const lateral = Math.abs(x * Math.cos(a) + y * Math.sin(a))
    const box = (x ? 25 : 53) * Math.abs(Math.cos(a)) + (x ? 24 : 10) * Math.abs(Math.sin(a))
    minGap = Math.min(minGap, lateral - box - r)
  }
}
assert(minGap > 4)
console.log('Calendar clearance', minGap)
for (let i = 0; i < 11; i++) {
  const { open } = joint(i * 43200 / 11)
  assert(open > 0.999999)
}
for (let i = 0; i < 60; i++) {
  for (let k = -60; k < 180; k++) {
    const { length, deflection } = drive(i + k / 120, i)
    const points = spine(length, deflection)
    let arc = 0
    for (let j = 1; j < points.length; j++) {
      const [x, y] = points[j], [u, v] = points[j-1]
      arc += Math.hypot(x - u, y - v)
    }
    assert(Math.abs(arc - length) < 1e-8)
    assert(Math.abs(drive(i + k / 120 + 60, i).deflection - deflection) < 1e-8)
  }
}
const cv = createCanvas(240, 240)
function frame(time, ambient) {
  draw(cv.getContext('2d'), cv.width, { time, ambient })
  return Buffer.from(cv.data())
}
for (let m = 0; m < 60; m++) {
  const t = (m % 12) * 3600 + m * 60
  assert(frame(t, 1).equals(frame(t + 59.98, 1)))
  assert(!frame(t, 0).equals(frame(t + 0.5, 0)))
}
for (const ambient of [0, 1]) {
  const data = frame(times.Pluck, ambient)
  let sum = 0
  for (let i = 0; i < data.length; i += 4) {
    const d = Math.hypot(i / 4 % 240 - 119.5, Math.floor(i / 960) - 119.5)
    if (d < 118) assert.equal(data[i + 3], 255)
    if (d > 121) assert.equal(data[i + 3], 0)
    sum += (data[i] + data[i + 1] + data[i + 2]) / 765
  }
  console.log(ambient ? 'Ambient' : 'Active','mean RGB', (100 * sum / (Math.PI * 120 * 120)).toFixed(2) + '%')
}
