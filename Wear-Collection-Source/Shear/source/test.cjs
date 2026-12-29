const assert = require('node:assert/strict')
const sharp = require('sharp')
const { state, svg } = require('./Shear.cjs')
const letters = require('./letters.json')

async function check() {
  for (const c of '0123456789') {
    const cmds = (a) => a[0].filter((v) => typeof v === 'string').join('')
    assert.equal(cmds(letters.hour[c]), cmds(letters.fine[c]))
    assert.equal(letters.hour[c][0].length, letters.fine[c][0].length)
  }
  let maxR = 0,
    peak = 0
  for (let i = 0; i < 1440; i++) {
    const time = i * 60
    const { h, m, a } = state({ time })
    assert.equal(h, String(Math.floor(i / 60) % 12 || 12))
    assert.equal(m, i % 60)
    assert.equal(a, (i % 60) * 6)
    if (i >= 720) continue
    const ambient = svg({ time, ambient: 1 }, 240)
    assert.equal(ambient, svg({ time: time + 59.75, ambient: 1 }, 240))
    for (let render of [ambient, svg({ time: time + 28 }, 240)]) {
      assert(!/NaN|undefined|Infinity/.test(render))
      const data = await sharp(Buffer.from(render)).removeAlpha().raw().toBuffer()
      let count = 0
      for (let p = 0; p < data.length; p += 3) {
        if (data[p] < 16) continue
        count++
        const x = ((p / 3) % 240) - 119.5,
          y = Math.floor(p / 720) - 119.5
        maxR = Math.max(maxR, Math.hypot(x, y))
      }
      if (render === ambient) peak = Math.max(peak, count / (Math.PI * 120 * 120))
    }
  }
  for (let i = 0; i < 900; i++) assert(!/NaN|undefined|Infinity/.test(svg(i / 60)))
  console.log({ maxR, peak })
  assert(maxR < 116)
  assert(peak < 0.15)
}
check().catch((err) => {
  console.error(err)
  process.exit(1)
})
