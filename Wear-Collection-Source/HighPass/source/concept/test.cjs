const { createCanvas } = require('@napi-rs/canvas')
const { init, draw, walker, times, story } = require('./studio.cjs')
const assert = require('node:assert/strict')
const profile = require('./route.json')
for (let t = 0; t < 86400; t += 60) {
  const p = walker(t),
    atTop = walker(t + 30),
    next = walker(t + 60)
  assert.equal(p.x, p.forward ? 74 : 406)
  assert.equal(atTop.y, Math.min(...profile))
  assert.notEqual(p.forward, next.forward)
  assert.ok(Math.abs(walker(t + 59.9999).x - next.x) < 0.001)
}
for (let i = 0; i < 7200; i++) {
  const t = i / 60,
    p = walker(t)
  assert(p.x >= 74 && p.x <= 406 && Number.isFinite(p.y))
  assert(Math.abs(walker(120 - t).x - p.x) < 1e-6)
}
for (let i = 1; i < 900; i++)
  assert(story('HighPass', i / 60).time > story('HighPass', (i - 1) / 60).time)
async function check() {
  await init()
  const canvas = createCanvas(480, 480)
  function render(time, ambient) {
    draw(canvas.getContext('2d'), 480, { time, ambient })
    const bytes = Buffer.from(canvas.data())
    assert.equal(bytes[3], 0)
    return bytes
  }
  for (const t of [0, 60, 3600, 20280, 23400, 43200, 86340]) {
    const a = render(t, true)
    assert(a.equals(render(t + 59.99, true)))
    assert(!a.equals(render(t + 60, true)))
    assert(!render(t, false).equals(render(t + 1, false)))
  }
  for (const mode of [false, true]) {
    const data = render(times.HighPass, mode)
    let count = 0,
      lit = 0
    for (let i = 0; i < data.length; i += 4) {
      if (data[i + 3] < 128) continue
      count++
      if (Math.max(data[i], data[i + 1], data[i + 2]) > 40) lit++
    }
    console.log(
      mode ? 'Ambient' : 'Active',
      ((100 * lit) / count).toFixed(2) + '% of dial above 40/255 in at least one channel',
    )
  }
  console.log('Passed route, turning points, movie timing, clipping and minute-only ambient updates.')
}
check().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
