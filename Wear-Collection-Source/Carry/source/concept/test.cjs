const assert = require('node:assert/strict')
const sharp = require('sharp')
const { svg, drive, reading, hourAngle, minuteAngle } = require('./Carry.cjs')
async function check() {
  for (let m = 0; m < 1440; m++) {
    const time = m * 60,
      { h, m: minute } = reading(time)
    assert.equal(h, Math.floor(m / 60) % 12 || 12)
    assert.equal(minute, m % 60)
    const state = drive(time + 1, true)
    assert.equal(state.upper, hourAngle(h - 1))
    assert.equal(state.lower, minuteAngle(minute))
    assert.equal(svg({ time, ambient: 1 }), svg({ time: time + 59.85, ambient: 1, animate: true }))
  }
  for (const t of [3600, 43200, 46800, 86400]) {
    assert.equal(drive(t, true).lower, minuteAngle(60))
    assert.equal(drive(t + 0.56, true).lower, minuteAngle(0))
  }
  for (let i = 0; i < 900; i++) assert(!/undefined|NaN|Infinity/.test(svg(i / 60)))
  let radius = 0,
    peak = 0
  for (let n = 0; n < 720; n++) {
    const time = n * 60 + ((n * 17) % 60)
    for (let ambient of [0, 1]) {
      const body = svg(
        { time, ambient, day: (n % 31) + 1, weekday: n % 7, temperature: [-27, 4, 45][n % 3] },
        240,
      )
      const data = await sharp(Buffer.from(body)).removeAlpha().raw().toBuffer()
      let lit = 0
      for (let i = 0; i < data.length; i += 3) {
        if (Math.max(data[i], data[i + 1], data[i + 2]) < 12) continue
        lit++
        radius = Math.max(radius, Math.hypot(((i / 3) % 240) - 119.5, Math.floor(i / 720) - 119.5))
      }
      if (ambient) peak = Math.max(peak, lit / (Math.PI * 120 * 120))
    }
  }
  console.log({ radius, peak })
  assert(radius < 114 && peak < 0.15)
}
check().catch((e) => {
  console.error(e)
  process.exit(1)
})
