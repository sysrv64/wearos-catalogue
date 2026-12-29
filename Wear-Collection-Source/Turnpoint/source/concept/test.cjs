const assert = require('node:assert/strict')
const sharp = require('sharp')
const { svg, trip, walk } = require('./Turnpoint.cjs')

async function check() {
  const reading = trip(35340)
  assert.equal(reading.eta, 36540)
  assert.equal(reading.countdown, 180)
  assert.equal(trip(walk.turned).end, trip(walk.turned).goal)
  assert(trip(walk.by).arrived)
  assert.throws(() => trip(0, { start: 0, by: 3601 }))
  const plans = [walk, { start: 86340, by: 89940 }, { start: 5 * 3600, by: 21600, turned: 18900 }]
  for (const plan of plans) {
    const turn = plan.turned ?? (plan.start + plan.by) / 2
    const home = 2 * turn - plan.start
    for (let t = plan.start; t <= home; t++) {
      const r = trip(t, plan)
      assert.equal(r.now + r.end, 0)
      assert(Math.abs((r.now - r.offset) * 10 - t) < 1e-7)
      assert(Math.abs((r.end - r.offset) * 10 - r.eta) < 1e-7)
      assert(Math.abs((r.goal - r.offset) * 10 - plan.by) < 1e-7)
      assert(r.eta <= plan.by && r.eta >= t)
      assert(r.end <= 90 && r.end >= 0)
      assert.equal(r.countdown, t < turn ? (plan.by + plan.start) / 2 - t : home - t)
    }
  }
  for (let i = 0; i < 900; i++) assert(!/undefined|NaN|Infinity/.test(svg(i / 60)))
  let radius = 0,
    peak = 0
  for (let m = 0; m <= 46; m++) {
    const time = walk.start + m * 60
    for (let ambient of [0, 1]) {
      const opt = { time, ambient, heartRate: m % 2 ? 188 : 72, charge: m % 2 ? 100 : 1 }
      const frame = svg(opt)
      if (ambient) assert.equal(frame, svg({ ...opt, time: time + 59.5 }))
      const buf = await sharp(Buffer.from(frame)).removeAlpha().raw().toBuffer()
      let lit = 0
      for (let p = 0; p < buf.length; p += 3) {
        if (Math.max(buf[p], buf[p + 1], buf[p + 2]) < 12) continue
        lit++
        radius = Math.max(radius, Math.hypot(((p / 3) % 480) - 239.5, Math.floor(p / 1440) - 239.5))
      }
      if (ambient) peak = Math.max(peak, lit / (Math.PI * 240 * 240))
    }
  }
  console.log({ radius, peak })
  assert(radius < 234 && peak < 0.15)
}
check().catch((e) => {
  console.error(e)
  process.exit(1)
})
