const assert = require('node:assert/strict')
const { createCanvas } = require('@napi-rs/canvas')
const { model, draw, profiles, slots, swatches, themes } = require('./studio.cjs')
assert.equal(new Set(swatches).size, 40)
assert.equal(themes.length, 6)
for (let time = 0; time < 86400; time++) {
  const m = model({ time })
  assert.equal(Number(m.hour), Math.floor(time / 3600))
  assert.equal(m.m, Math.floor(time / 60) % 60)
  assert.equal(m.sec, time % 60)
  if (m.sec === 0) {
    const h = model({ time, format24: false, leading: false }).hour
    assert.equal(h, String(Math.floor(time / 3600) % 12 || 12))
  }
}
assert.equal(model({ time: 86400 }).hour, '00')
assert.equal(model({ time: 86399.999 }).m, 59)
assert.equal(model({ time: 12 * 3600, format24: false }).hour, '12')
assert.equal(model({ time: 59.9, smooth: false }).innerPhase, 0)
assert.ok(model({ time: 59.99 }).innerPhase > 0.99)
const cv = createCanvas(240, 240),
  c = cv.getContext('2d')
const render = (o) => {
  draw(c, 240, o)
  return Buffer.from(cv.data())
}
for (let aod = 0; aod < 4; aod++)
  for (let p of profiles) {
    const o = { ...p, ambient: true, aod }
    assert.ok(render({ ...o, time: 86340 }).equals(render({ ...o, time: 86399.998 })))
  }
for (const p of profiles)
  for (let mode = 0; mode < 3; mode++)
    for (let index = 0; index < 3; index++) {
      draw(c, 240, { ...p, mode, index, time: 86399.9 })
    }
for (let key of [...slots, 'zone', 'alarm', 'goal']) draw(c, 240, { fields: Array(5).fill(key) })
console.log(
  'All 86,400 second readings, 1,440 twelve-hour minutes, rollover, 24 AOD comparisons, 54 active combinations and field glyphs passed.',
)
