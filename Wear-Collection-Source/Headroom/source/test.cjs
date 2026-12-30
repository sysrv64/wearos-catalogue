const { draw, details, story, timeText, palettes } = require('./studio.cjs')
const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const cv = createCanvas(160, 160),
  c = cv.getContext('2d')
const see = (min, sample = 0) => details({ time: min * 60, sample }).item
assert.equal(see(608).remain, 22)
assert.equal(see(629).remain, 1)
assert.equal(see(630).active, true)
assert.equal(see(630).remain, 25)
assert.equal(see(642).remain, 13)
assert.equal(see(655).remain, 65)
assert.equal(see(1438, 1).remain, 7)
assert.equal(timeText(see(1438, 1).target), '00:05')
assert.equal(see(1190), null)
for (let j = 0; j < 1440; j++) {
  const time = j * 60 + 13
  const scenario = { time, palette: j % 6, sample: j % 5, date: new Date(2026, 11, 1 + (j % 31)) }
  const { item, minute } = details(scenario)
  assert.equal(minute, j)
  assert.equal(timeText(minute).length, 5)
  if (item) assert(item.remain > 0 && item.target === minute + item.remain)
  draw(c, 160, scenario)
}
for (let p = 0; p < palettes.length; p++) {
  for (const time of [0, 608 * 60, 630 * 60, 1438 * 60]) {
    const scene = { time, palette: p, sample: time === 1438 * 60 ? 1 : 0, ambient: true }
    draw(c, 160, scene)
    const a = Buffer.from(cv.data())
    draw(c, 160, { ...scene, time: time + 59.9, expand: 1 })
    assert(a.equals(cv.data()))
  }
  for (const steps of [0, 99999, 100000])
    draw(c, 160, { time: 66660, palette: p, metrics: { steps, heart: 199, battery: 100, temp: -35 } })
}
for (let i = 0; i < 900; i += 12) draw(c, 160, story('Headroom', i / 60))
console.log(
  '1,440 minute states, event boundaries, cross-midnight countdown, high values and ambient invariance passed.',
)
const { countdown } = require('./studio.cjs')
for (const boundary of [630, 655, 1445]) {
  const sample = boundary === 1445 ? 1 : 0
  for (let i = 1; i < 60; i++) {
    const { item, second } = details({ time: boundary * 60 - i, sample })
    assert.equal(countdown(item, second).suffix, i + 's')
    assert.equal(countdown(item, second, true).suffix, '1m')
  }
}
assert.equal(timeText(629.91), '10:29')
assert.equal(countdown(see(630)).suffix, '25m')
assert.equal(countdown(see(655)).suffix, '1h5m')
assert.equal(countdown(null), null)
for (const ambient of [true, false]) {
  for (const battery of [null, 0, 9, 82, 100])
    draw(c, 160, { ambient, metrics: { battery, steps: null, heart: null, temp: null } })
}
console.log('177 second-level transitions, missing battery and long waits passed.')
