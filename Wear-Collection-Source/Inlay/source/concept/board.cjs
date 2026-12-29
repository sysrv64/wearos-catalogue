const { createCanvas } = require('@napi-rs/canvas')
const { draw } = require('./studio.cjs')
const tile = 1440
const cv = createCanvas(2 * tile, 2 * tile),
  c = cv.getContext('2d')
const tiles = [
  { minute: 609, palette: 0, paper: '#dce3ff' },
  { minute: 676, palette: 2, paper: '#ffdae4' },
  { minute: 671, palette: 1, paper: '#d4f3da' },
  { minute: 609, palette: 0, ambient: true, paper: '#242635' },
]
for (let [i, slot] of tiles.entries()) {
  c.save()
  c.translate((i % 2) * tile, Math.floor(i / 2) * tile)
  c.fillStyle = slot.paper
  c.fillRect(0, 0, tile, tile)
  const n = tile * 0.859375
  const dial = createCanvas(Math.round(n), Math.round(n))
  draw(dial.getContext('2d'), dial.width, {
    time: slot.minute * 60 + 4,
    palette: slot.palette,
    ambient: !!slot.ambient,
  })
  c.drawImage(dial, (tile - dial.width) / 2, (tile - dial.height) / 2)
  c.restore()
}
require('fs').writeFileSync(__dirname + '/../Inlay/Inlay.png', cv.toBuffer('image/png'))
