const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { draw, belt, transmission, times } = require('./studio.cjs')
let closest = Infinity
for (let second = 0; second < 86400; second++) {
  const { wheels } = transmission(Math.floor(second / 3600), (second % 3600) / 60)
  const track = belt(wheels)
  assert(track.route.at(-1).b === track.route[0].a)
  for (let i = 0; i < 3; i++) {
    const a = wheels[i],
      b = wheels[(i + 1) % 3]
    const visible = [72, 54, 42]
    closest = Math.min(closest, Math.hypot(a.x - b.x, a.y - b.y) - visible[i] - visible[(i + 1) % 3])
    assert(Math.hypot(a.x - 240, a.y - 240) + a.r <= 222.001)
  }
  const [x, y] = track.at((second % 60) / 60)
  assert(Number.isFinite(x + y))
  for (const a of wheels) assert(Math.hypot(a.x - x, a.y - y) >= a.r - 1e-5)
}
assert(closest >= 5.99)
console.log('86400 seconds. Smallest wheel gap', closest)
const canvas = createCanvas(320, 320)
function frame(face, time, ambient) {
  draw(canvas.getContext('2d'), 320, { face, time, ambient })
  return Buffer.from(canvas.data())
}
for (const face of Object.keys(times)) {
  for (const t of [0, 3660, 10800, 21600, 36540, 43200, 45240, 63960, 85920, 86340]) {
    assert(frame(face, t, 1).equals(frame(face, t + 59.98, 1)))
    assert(!frame(face, t, 0).equals(frame(face, t + 29, 0)))
  }
  for (const ambient of [0, 1]) {
    const data = frame(face, times[face], ambient)
    let energy = 0
    for (let i = 0; i < data.length; i += 4) {
      const d = Math.hypot(((i / 4) % 320) - 159.5, Math.floor(i / 1280) - 159.5)
      if (d < 158) assert(data[i + 3] === 255)
      if (d > 161) assert(data[i + 3] === 0)
      energy += (data[i] + data[i + 1] + data[i + 2]) / 765
    }
    console.log(
      face,
      ambient ? 'ambient' : 'active',
      'mean RGB',
      ((100 * energy) / (Math.PI * 160 * 160)).toFixed(2) + '%',
    )
  }
}
