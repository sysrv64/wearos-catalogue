const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { draw, pose, profile, story, bloom } = require('./original-studio.cjs')
const tau = 2 * Math.PI
const cv = createCanvas(160, 160),
  ctx = cv.getContext('2d')
for (let n = 1; n <= 12; n++) {
  const p = profile(n)
  const peaks = p.filter((r, i) => r >= p[(i + 1) % p.length] && r > p[(i + p.length - 1) % p.length])
  assert.equal(peaks.length, n)
  assert.equal(p[0], Math.max(...p))
  for (let j = 0; j < 60; j++)
    for (let k = 0; k < 360; k++) {
      const r = bloom(n === 1 ? 12 : n - 1, n, j / 59, (k * tau) / 360)
      assert(r >= 53 && r <= 166)
    }
}
for (let j = 0; j < 1440; j++) {
  const time = 60 * j + 21.25
  const st = pose({ time })
  assert.equal(st.to, Math.floor(j / 60) % 12 || 12)
  assert(Math.abs(st.hour - ((time % 43200) * tau) / 43200) < 1e-10)
  assert(Math.abs(st.minute - ((time % 3600) * tau) / 3600) < 1e-10)
  assert(Math.abs(st.second - (21.25 * tau) / 60) < 1e-10)
  draw(ctx, cv.width, { time, palette: j % 4 })
}
for (let j = 0; j < 12; j++) {
  draw(ctx, 160, { time: j * 3600, ambient: true })
  const saved = Buffer.from(cv.data())
  draw(ctx, 160, { time: j * 3600 + 59.9, ambient: true })
  assert(saved.equals(cv.data()))
}
for (let i = 0; i < 900; i += 10) draw(ctx, 160, story('Floret', i / 60))
console.log(
  '12 peak counts, 1,440 minute poses, transition bounds, ambient invariance and demo samples passed',
)
