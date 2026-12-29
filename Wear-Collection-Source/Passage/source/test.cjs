const sharp = require('sharp')
const assert = require('node:assert/strict')
const { svg, story, clock, route } = require('./Passage.cjs')

async function check() {
  assert.equal(clock(-1).join(':'), '23:59')
  assert.equal(clock(1440).join(':'), '00:00')
  assert.deepEqual(route(0), [240, 240])
  assert.equal(story(6.6).now, 615)
  assert.equal(story(13).now, 623)
  for (let i = 0; i <= 900; i++) {
    const data = svg(i / 60, 480)
    assert(!/NaN|Infinity|undefined/.test(data))
  }
  for (const now of [0, 538, 609, 615, 619, 671, 720, 1439]) {
    for (const ambient of [0, 1]) {
      const pixels = await sharp(Buffer.from(svg({ now, train: now + 14, ambient }, 480)))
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
      console.log(
        clock(now).join(':'),
        ambient ? 'AOD' : 'Active',
        maxRadius.toFixed(2),
        ((100 * lit) / (Math.PI * 240 * 240)).toFixed(1) + '%',
      )
      assert(maxRadius < 226)
      if (ambient) assert(lit / (Math.PI * 240 * 240) < 0.15)
    }
  }
}
check().catch((err) => {
  console.error(err)
  process.exit(1)
})
