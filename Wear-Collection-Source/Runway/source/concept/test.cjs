const { createCanvas } = require('@napi-rs/canvas')
const { draw, times, stamp, story, interval } = require('./studio.cjs')
const assert = require('node:assert/strict')
for (let t = 0; t < 86400; t++) {
  const { go, remain, age } = interval(t)
  assert.equal(go, t % 90 < 60)
  assert.equal(age + remain, go ? 60 : 30)
  assert(remain > 0)
  assert.equal(+stamp(t), Math.floor(t / 3600) * 100 + (Math.floor(t / 60) % 60))
}
assert.equal(stamp(86400), '0000')
const n = 160,
  cv = createCanvas(n, n)
for (const face of Object.keys(times)) {
  function capture(time, ambient) {
    draw(cv.getContext('2d'), n, { face, time, ambient })
    const pixels = Buffer.from(cv.data())
    assert.equal(pixels[3], 0)
    return pixels
  }
  for (let i = 0; i < 1440; i++) {
    const buf = capture(60 * i, true)
    assert(buf.equals(capture(60 * i + 59.98, true)))
    assert(!buf.equals(capture(60 * i + 60, true)))
  }
  for (const t of [0, 1, 3, 28, 53, 58, 59.9, 89, 90, 4532, 86399.9]) {
    assert(!capture(t, false).equals(capture(t + 0.25, false)))
  }
  assert(story(face, 14.99).time > story(face, 0).time)
  console.log(face, 'Passed every AOD minute, changing frames and midnight.')
}
