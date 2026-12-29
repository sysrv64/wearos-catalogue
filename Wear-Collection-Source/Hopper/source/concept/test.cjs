const { draw, beads, times } = require('./studio.cjs')
const { createCanvas } = require('@napi-rs/canvas')
const assert = require('node:assert/strict')
let gap = Infinity
for (let k = 0; k < 60 * 96; k++) {
  const ps = beads(k / 96)
  assert.equal(ps.length, 60)
  for (const [i, [x, y]] of ps.entries()) {
    assert(Math.hypot(x, y) < 220)
    assert(Math.max(16 - Math.abs(x), (Math.abs(y) - 32.7 - 0.445 * Math.abs(x)) / 1.095) > 9.6)
    for (let b = 0; b < i; b++) gap = Math.min(gap, (ps[b][0] - x) ** 2 + (ps[b][1] - y) ** 2)
  }
}
console.log('Minimum visible gap at 96 samples/s:', Math.sqrt(gap) - 19.2)
assert(gap > 19.2 ** 2)
for (let i = 0; i < 60; i++) {
  const p = beads(i + 0.48)
  assert.equal(p.filter(([x, y]) => y > 40).length, i)
  assert.equal(p.filter(([x, y]) => y < -40).length, 59 - i)
  assert.equal(p.filter(([x, y]) => !x && !y).length, 1)
  assert.equal(beads(60 + i + 0.48).filter(([x, y]) => y < -40).length, i)
}
const cv = createCanvas(240, 240)
function frame(time, ambient) {
  draw(cv.getContext('2d'), 240, { time, ambient })
  return Buffer.from(cv.data())
}
for (let m = 0; m < 60; m++) {
  const t = (m % 24) * 3600 + m * 60
  assert(frame(t, 1).equals(frame(t + 59.98, 1)))
  assert(!frame(t, 0).equals(frame(t + 0.5, 0)))
}
for (const ambient of [0, 1]) {
  const data = frame(times.Hopper, ambient)
  let sum = 0
  for (let i = 0; i < data.length; i += 4) {
    const d = Math.hypot(((i / 4) % 240) - 119.5, Math.floor(i / 960) - 119.5)
    if (d < 118) assert.equal(data[i + 3], 255)
    if (d > 121) assert.equal(data[i + 3], 0)
    sum += (data[i] + data[i + 1] + data[i + 2]) / 765
  }
  console.log(
    ambient ? 'AOD' : 'Active',
    'mean RGB',
    ((100 * sum) / (Math.PI * 120 * 120)).toFixed(2) + '%',
  )
}
