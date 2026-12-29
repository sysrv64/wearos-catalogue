const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { draw, sweep, story, arrange } = require('./studio.cjs')
for (let t = 0; t < 86400; t += 60) {
  const slots = arrange(t)
  assert(slots.every(Number.isInteger))
  assert.notEqual(slots[0], slots[1])
  const start = sweep(t),
    end = sweep(t + 59.9999)
  assert.equal(start.minute, start.base)
  assert.equal(start.right - start.left, 60)
  for (const x of [end.left, end.right, end.minute]) {
    assert(Math.abs(x - (start.base + 1)) < 0.0001)
  }
  for (let s = 0; s < 60; s++) {
    const { left, right, center } = sweep(t + s)
    assert(Math.abs(right - left - (60 - s)) < 1e-7)
    assert(Math.abs((right + left) / 2 - center) < 1e-7)
  }
}
const S = 192,
  cv = createCanvas(S, S),
  ctx = cv.getContext('2d')
function snapshot(time, ambient = false) {
  draw(ctx, S, { time, ambient })
  const buf = Buffer.from(cv.data())
  assert.equal(buf[3], 0)
  return buf
}
for (let t = 0; t < 86400; t += 60) {
  const a = snapshot(t, true)
  assert(a.equals(snapshot(t + 59.99, true)))
  assert(!a.equals(snapshot(t + 60, true)))
}
for (let t of [0, 0.16, 0.5, 1.1, 59, 59.97, 3000, 3600, 21540, 43200, 83982, 86399.92]) {
  assert(!snapshot(t).equals(snapshot(t + 0.1)))
}
for (let i = 1; i < 900; i++) assert(story('Verge', i / 60).time > story('Verge', (i - 1) / 60).time)
console.log('Passed all 86400 seconds, all 1440 slot and ambient states, rollover and motion checks.')
