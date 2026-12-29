const assert = require('node:assert/strict')
const { choose, clear, layout, movement, svg } = require('./Perch.cjs')
const sharp = require('sharp')
const valid = (data) => assert.doesNotMatch(data, /NaN|Infinity|undefined/)
const stats = { stem: 0, twig: 0 }
for (let n = 0; n < 720; n++) {
  const t = n * 60
  const plan = choose(t)
  assert.ok(!plan.fallback)
  stats[plan.side ? 'twig' : 'stem']++
  assert.equal(choose(t + 59.9), plan)
  assert.equal(choose(t + 43200), plan)
  assert.equal(layout(t).ha, n / 2)
  assert.equal(layout(t).ma, (n % 60) * 6)
  for (let k = 0; k < 60; k++) {
    assert.ok(clear(t + k, Math.floor(k / 10) / 5, plan), 'Rest clearance at ' + (t + k))
  }
  const ambient = svg({ time: t, ambient: 1 })
  assert.equal(ambient, svg({ time: t + 59.99, animate: true, ambient: 1 }))
  valid(ambient)
  valid(svg({ time: t + 42 }))
  for (let j = 0; j <= 60; j++) {
    const { foot, face, angle, nod, wing } = movement(t + (j * 1.24) / 60, true)
    const turn = (x, y, degrees) => {
      const a = (degrees * Math.PI) / 180
      return [x * Math.cos(a) - y * Math.sin(a), y * Math.cos(a) + x * Math.sin(a)]
    }
    const [wx, wy] = turn(-35, -4, wing)
    for (const [x, y] of [
      [34, -34],
      [-44, -34],
      [10, -49],
      [24, -42],
      [-25, -17],
      [3 + wx, -24 + wy],
    ]) {
      const [x1, y1] = turn(x, y + 9, nod)
      const [x2, y2] = turn(x1 * face, y1 - 9, angle)
      assert.ok(Math.hypot(foot[0] + x2, foot[1] + y2) < 182)
    }
  }
}
for (let k = 0; k < 900; k++) valid(svg(k / 60))
async function raster() {
  for (const theme of [0, 1, 2]) {
    for (const ambient of [0, 1]) {
      const { data, info } = await sharp(Buffer.from(svg({ theme, ambient }, 480)))
        .ensureAlpha()
        .raw()
        .toBuffer({ resolveWithObject: true })
      assert.equal(info.width, 480)
      assert.equal(data[3], 0)
      assert.equal(data[4 * (240 * 480 + 240) + 3], 255)
    }
  }
  console.log('Passed all twelve hours, six palette states and 900 film frames.', stats)
}
raster().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
