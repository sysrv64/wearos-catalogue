const assert = require('node:assert/strict')
const { draw, model, profiles, story } = require('./studio.cjs')
const { createCanvas } = require('@napi-rs/canvas')
const cv = createCanvas(200, 200),
  c = cv.getContext('2d')
function frame(o) {
  draw(c, 200, o)
  return Buffer.from(cv.data())
}
for (let m = 0; m < 1440; m++) {
  const o = model({ time: m * 60, event: m + 31 })
  assert.equal(o.spare, 15)
  assert.equal(o.clock, [Math.floor(m / 60), m % 60].map((x) => String(x).padStart(2, '0')).join(':'))
  assert.equal(model({ time: m * 60, event: m + 16 }).spare, 0)
  assert.equal(model({ time: m * 60, event: m + 15 }).spare, -1)
}
assert.equal(model({ event: null }).daily, true)
assert.equal(model({ time: 38460 }).daily, true)
assert.equal(model({ time: 86340, event: 1455 }).spare, 0)
assert.equal(model({ time: 86400, event: 1455 }).spare, -1)
assert.equal(model({ time: 86400, format24: false }).clock, '12:00')
assert.equal(model({ time: 3600, format24: false, leading: false }).clock, '1:00')
assert.equal(model({ time: 36540 }).day, 'Wed 9')
for (const p of profiles) {
  for (let aod = 0; aod < 3; aod++)
    for (const daily of [true, false]) {
      let o = { ...p, ambient: true, aod, daily }
      const time = Math.floor(model(p).time / 60) * 60
      assert.ok(frame({ ...o, time }).equals(frame({ ...o, time: time + 59.99 })))
    }
}
for (let variant = 1; variant <= 3; variant++)
  for (const bearing of [0, 90, 135, 180, 225, 270]) {
    for (const time of [0, 40260, 86340]) {
      frame({
        time,
        variant,
        bearing,
        event: time / 60 + 54,
        temp: -40,
        steps: 99999,
        kcal: 4999,
        watch: 100,
        phone: 100,
        heart: 200,
        walk: 99,
        km: 9.9,
        place: 'North Station',
      })
    }
  }
for (let t = 0; t < 15; t++) frame(story('Waymark', t))
console.log(
  'Passed 1,440 clock and margin checks, 36 ambient comparisons, 54 dense renders and 15 film samples.',
)
assert.equal(model().depart, '10:24')
assert.equal(model({ event: 1450, walk: 16 }).depart, '23:54')
assert.equal(model({ time: 37440 }).spare, 0)
assert.equal(model({ time: 37500 }).spare, -1)
for (let variant = 1; variant <= 3; variant++) {
  const now = { variant, time: 37440 }
  assert.ok(!frame(now).equals(frame({ ...now, time: 37500 })))
  assert.ok(!frame(now).equals(frame({ ...now, time: 37380 })))
  assert.ok(!frame({ ...now, daily: true }).equals(frame(now)))
}
console.log('Departure, midnight wrap, three badge states and daily fallback passed.')
