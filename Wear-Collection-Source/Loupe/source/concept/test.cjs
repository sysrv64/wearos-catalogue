const assert = require('node:assert/strict')
const sharp = require('sharp')
const { svg, story, dialState, slots } = require('./Loupe.cjs')
const rad = (a) => (a * Math.PI) / 180
const separation = (a, b) => Math.abs(((((a - b) % 360) + 540) % 360) - 180)
const distanceToRay = (a, b) => 68 * Math.sin(rad(Math.min(90, separation(a, b))))
async function check() {
  // Check every minute of both halves of a day. The four compact dials
  // have a 38-unit nominal radius. Expanded variants use wider sectors.
  for (let n = 0; n < 1440; n++) {
    const { ha, ma, hour, minute } = dialState(n * 60)
    assert.equal(hour, String(Math.floor(n / 60) % 12 || 12))
    assert.equal(minute, String(n % 60).padStart(2, '0'))
    assert.equal(ha % 360, 30 * (Number(hour) % 12))
    assert.equal(ma % 360, 6 * Number(minute))
    assert(
      Math.hypot(
        183 * Math.cos(rad(ma)) - 126 * Math.cos(rad(ha)),
        183 * Math.sin(rad(ma)) - 126 * Math.sin(rad(ha)),
      ) > 56,
    )
    const cells = slots(ha, ma)
    assert.equal(cells.length, 4)
    for (let i = 0; i < cells.length; i++) {
      const { a, size } = cells[i]
      assert(size > 0.75 && size <= 1)
      assert(distanceToRay(a, ha) > 38 * size + 10.9)
      assert(distanceToRay(a, ma) > 38 * size + 6.9)
      for (const other of cells.slice(i + 1)) {
        assert(136 * Math.sin(rad(separation(a, other.a) / 2)) > 38 * (size + other.size))
      }
    }
  }
  console.log('All 1,440 time states, lens distances and compact slot clearances passed.')
  for (const t of [0, 0.9, 4.5, 4.67, 4.9, 8.25, 10.2, 11.56, 12.2, 14.1]) {
    assert(!/NaN|Infinity|undefined/.test(svg(story(t))))
  }
  for (const time of [0, 8 * 3600 + 58 * 60, 36594, 40260, 43200, 86399]) {
    for (const ambient of [0, 1]) {
      const pixels = await sharp(Buffer.from(svg({ time, ambient })))
        .removeAlpha()
        .raw()
        .toBuffer()
      let maxRadius = 0,
        lit = 0
      for (let p = 0; p < pixels.length; p += 3) {
        if (Math.max(pixels[p], pixels[p + 1], pixels[p + 2]) < 12) continue
        lit++
        maxRadius = Math.max(
          maxRadius,
          Math.hypot(((p / 3) % 480) - 239.5, Math.floor(p / 1440) - 239.5),
        )
      }
      const fraction = lit / (Math.PI * 240 * 240)
      console.log(
        time,
        ambient ? 'AOD' : 'Active',
        maxRadius.toFixed(1),
        (100 * fraction).toFixed(1) + '%',
      )
      assert(maxRadius < 235)
      if (ambient) assert(fraction < 0.15)
    }
  }
}
check().catch((err) => {
  console.error(err)
  process.exit(1)
})
