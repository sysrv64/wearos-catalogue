const { createCanvas } = require('@napi-rs/canvas')
const { draw, times, pen, letters, story } = require('./studio.cjs')
const assert = require('node:assert/strict')
for (let n = 0; n < 7200; n++) {
  const time = n / 60,
    p = pen(time)
  assert.equal(p.index, Math.floor(n / 900) % 4)
  assert.equal(p.erase, n >= 3600)
  assert(p.f >= 0 && p.f < 1)
  const { x, y } = p.point
  assert(Number.isFinite(x + y) && Math.hypot(x - 240, y - 240) < 224)
  assert.equal(letters[p.index].strokes.length, p.index ? 1 : 2)
}
for (let t = 0; t < 86400; t += 15) {
  assert.equal(pen(t).f, 0)
  assert.equal(pen(t).index, (t / 15) % 4)
  assert.equal(pen(t).erase, Math.floor(t / 60) % 2 === 1)
}
const n = 480,
  canvas = createCanvas(n, n)
function frame(time, ambient = false, reveal = false) {
  draw(canvas.getContext('2d'), n, { time, ambient, reveal })
  const bytes = Buffer.from(canvas.data())
  assert.equal(bytes[3], 0)
  return bytes
}
for (const t of [0, 60, 3600, 43200, 61200, 86340]) {
  const a = frame(t, true)
  assert(a.equals(frame(t + 59.99, true)))
  assert(!a.equals(frame(t + 60, true)))
  assert(!frame(t).equals(frame(t + 1)))
  assert(!frame(t).equals(frame(t, false, true)))
}
for (const t of [0, 15, 30, 45, 60, 75, 90, 105, 120]) {
  const n = frame(t)
  assert(n.equals(frame(t + 86400)))
}
const area = (time) => {
  const buf = frame(time)
  let count = 0
  for (let i = 0; i < buf.length; i += 4) count += Number(buf[i + 1] > 210)
  return count
}
for (let t = 0; t < 60; t += 15) {
  assert(area(t + 15) > area(t))
  assert(area(t + 75) < area(t + 60))
}
assert.equal(story('Ink', 15).time - story('Ink', 0).time, 120)
console.log(
  'Passed pen path, quarter transitions, fill and erase, midnight, overlap times, scale and AOD tests.',
)
