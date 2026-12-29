// Independent wrist studies. All lengths in a 480 unit square.
const { createCanvas, Path2D } = require('@napi-rs/canvas')
const letters = require('./letters.json')
const { sin, cos, PI, max, min, floor } = Math
const clamp = (x) => min(1, max(0, x))
const ramp = (t, a, b) => {
  const x = clamp((t - a) / (b - a))
  return x * x * (3 - 2 * x)
}
const two = (n) => String(n).padStart(2, '0')
const paths = {}
function lettering(c, text, x, y, size, color, options = {}) {
  const { face = 'text', track = 0, width = 500, scale = 1, align = 0, outline = 0 } = options
  const f = letters[face],
    items = Array.from(text, (ch) => f[ch])
  const start = items[0][1][0],
    end = items.at(-1)
  const w = items.reduce((s, v) => s + v[2] + track, 0) - track - start - end[2] + end[1][2]
  const ky = size / f.H[1][3],
    kx = min(width / w, ky * scale)
  c.save()
  c.translate(x - ((1 + align) * kx * w) / 2, y + size / 2)
  c.scale(kx, -ky)
  c.translate(-start, 0)
  if (typeof color === 'function') color = color(ky)
  c.fillStyle = color
  c.strokeStyle = color
  c.lineWidth = outline / kx
  for (let [d, box, adv] of items) {
    if (d) {
      const v = (paths[d] ??= new Path2D(d))
      if (outline) c.stroke(v)
      else c.fill(v)
    }
    c.translate(adv + track, 0)
  }
  c.restore()
}
function line(c, x, y, u, v, col, w = 1) {
  c.beginPath()
  c.moveTo(x, y)
  c.lineTo(u, v)
  c.strokeStyle = col
  c.lineWidth = w
  c.stroke()
}
function disc(c, x, y, r, col, sw = 0) {
  c.beginPath()
  c.arc(x, y, r, 0, 2 * PI)
  if (sw) {
    c.lineWidth = sw
    c.strokeStyle = col
    c.stroke()
  } else {
    c.fillStyle = col
    c.fill()
  }
}
function shade(c, a, f) {
  if (a <= 0) return
  c.save()
  c.globalAlpha *= a
  f()
  c.restore()
}
const tau = 2 * PI,
  mod = (x, n) => ((x % n) + n) % n

const profile = require('./route.json')
const times = { HighPass: 10 * 3600 + 8 * 60 + 47.4 }
const red = '#ff342e'
let terrain
async function init(terrainPath) {
  if (typeof document === 'undefined') {
    terrain = await require('@napi-rs/canvas').loadImage(
      terrainPath || require('node:path').join(__dirname, 'terrain.png'),
    )
  } else {
    terrain = new Image()
    terrain.src = 'data:image/webp;base64,__TERRAIN__'
    await terrain.decode()
  }
}
function grad(c, x, y, u, v, ...colors) {
  const g = c.createLinearGradient(x, y, u, v)
  colors.forEach((col, i) => g.addColorStop(i / (colors.length - 1), col))
  return g
}
function ring(c, r, w, col) {
  disc(c, 240, 240, r, col, w)
}
function poly(c, pts, col, w = 0) {
  const p = new Path2D()
  p.moveTo(pts[0], pts[1])
  for (let k = 2; k < pts.length; k += 2) p.lineTo(pts[k], pts[k + 1])
  p.closePath()
  if (w) {
    c.strokeStyle = col
    c.lineWidth = w
    c.stroke(p)
  } else {
    c.fillStyle = col
    c.fill(p)
  }
}
function radial(c, x, y, a, f) {
  c.save()
  c.translate(x, y)
  c.rotate(a)
  f()
  c.restore()
}
function metal(c, x, y, r) {
  return grad(
    c,
    x - r,
    y - r * 0.7,
    x + r,
    y + r * 0.7,
    '#535b5e',
    '#f5f6f2',
    '#9ea5a6',
    '#576266',
    '#d2d6d6',
    '#f8f9f3',
    '#555f60',
  )
}
function indexes(c, aod) {
  if (!aod) {
    ring(c, 223, 34, grad(c, 110, 43, 398, 442, '#21352c', '#52715a', '#172e25', '#435f50', '#101e1a'))
    ring(c, 206, 6, '#020705')
    ring(c, 207.6, 1.1, metal(c, 240, 240, 210))
    ring(c, 210.4, 1, '#93a593')
    ring(c, 237, 5, '#0a0f0e')
    ring(c, 234.7, 1.2, '#738075')
    for (let k = 0; k < 600; k++)
      radial(c, 240, 240, (k * tau) / 600, () =>
        line(c, 0, -234, 0, -211, k % 2 ? '#00000034' : '#ffffff13', 0.5),
      )
  }
  for (let i = 0; i < 60; i++)
    radial(c, 240, 240, (i * tau) / 60, () => {
      if (i % 5) {
        if (!aod) line(c, 0, -230, 0, -221, '#e0e9e1', 2.1)
        return
      }
      if (aod) {
        line(c, 0, -227, 0, i ? -206 : -217, '#888f90', i ? 3 : 4)
        return
      }
      if (!i) {
        line(c, 0, -231, 0, -214, '#d9e3dc', 4)
        return
      }
      const b = i % 15 === 0 ? 9 : 6.2
      const h = i % 15 === 0 ? 191 : 188
      const shape = [-b, -231, b, -231, b, -h - 4, b - 3, -h, -b + 3, -h, -b, -h - 4]
      for (let j = 0; j < 7; j++) {
        c.save()
        c.translate(0.55, 1 + j * 0.5)
        poly(c, shape, '#00050027', j * 1.1 + 0.4)
        c.restore()
      }
      poly(c, shape, '#030505', 2.7)
      poly(
        c,
        shape,
        grad(c, -b, 0, b, 0, '#edf1f1', '#868c89', '#c8d0ce', '#fdfefa', '#717a7b', '#454d4d'),
      )
      poly(c, [-b, -231, b, -231, b - 2.2, -228, -b + 2.2, -228], '#fafbf7')
      poly(c, [-b, -h - 4, b, -h - 4, b - 3, -h, -b + 3, -h], '#575d5d')
      c.fillStyle = '#17201f'
      c.fillRect(-b + 2.1, -227, 2 * b - 4.2, 222 - h)
      c.fillStyle = '#f3f9ed'
      c.fillRect(-b + 3.2, -225.7, 2 * b - 6.4, 219 - h)
    })
}
// A red rectangular 1 and an extended, hand-drawn 2.
function twelve(c, aod) {
  const twoPath = new Path2D(
    'M-8 9 V7 Q-8 0 0 0 H24 Q33 0 33 9 V14 Q33 21 25 22.5 L3 26 Q1 26.5 1 28 V30 H33 V38 H-8 V28 Q-8 20 0 19 L21 15.5 Q24 15 24 13 V11 Q24 8 21 8 H3 Q1 8 1 10 V12 H-8Z',
  )
  c.save()
  c.translate(237, 44)
  for (const s of aod ? [0] : [3, 0]) {
    c.save()
    c.translate(0, s)
    const color = s
      ? '#0009'
      : aod
        ? '#9ba3a5'
        : grad(c, 0, 0, 0, 38, '#ffffff', '#e4eaea', '#ffffff', '#aebabb')
    c.fillStyle = s ? '#0009' : aod ? '#bf443b' : grad(c, 0, 0, 0, 38, '#ff6250', red, '#d10c13')
    c.fillRect(-24, 0, 9.3, 38)
    c.fillStyle = color
    c.fill(twoPath)
    c.restore()
  }
  c.restore()
}
function counter(c) {
  const x = 240,
    y = 350
  disc(c, x, y + 2, 55, '#00000090')
  disc(c, x, y, 52.2, '#0b0e0e')
  disc(c, x, y, 50.7, metal(c, x, y, 50))
  disc(c, x, y, 49.5, '#333e3c')
  disc(c, x, y, 48, metal(c, x, y, 38))
  for (let i = 0; i < 20; i++) disc(c, x, y, 48 - i * 0.48, i % 2 ? '#ffffff2b' : '#00000021', 0.35)
  for (let i = 0; i < 60; i++)
    radial(c, x, y, (i * tau) / 60, () => {
      line(c, 0, -47, 0, i % 5 ? -43.8 : -39.6, '#182321', i % 5 ? 0.9 : 1.9)
    })
  disc(c, x, y, 38.6, '#151e1e')
  disc(
    c,
    x,
    y,
    36.9,
    grad(c, x - 18, y - 31, x + 17, y + 39, '#06100e', '#172822', '#233a31', '#0a0f10'),
  )
  disc(c, x, y, 36.6, '#8e9990', 0.65)
  for (let i = 0; i < 36; i++) disc(c, x, y, i, '#0003', 0.35)
}
function dial(c, aod) {
  c.fillStyle = '#000'
  c.fillRect(0, 0, 480, 480)
  if (!aod) c.drawImage(terrain, 0, 0, 480, 480)
  indexes(c, aod)
  twelve(c, aod)
  if (aod) return
  lettering(c, 'HIGH PASS', 240, 106, 11.5, '#e3e9e6', { face: 'strong', track: 220 })
  counter(c)
}
function sample(x) {
  let u = min(332, max(0, x - 74)),
    i = floor(u)
  return profile[i] + ((profile[i + 1] ?? profile[i]) - profile[i]) * (u - i)
}
function walker(time) {
  let sec = mod(time, 60),
    forward = mod(time, 120) < 60,
    u = forward ? sec : 60 - sec,
    x = u <= 30 ? 74 + (167 * u) / 30 : 241 + (165 * (u - 30)) / 30
  return { sec, forward, x, y: sample(x) }
}
function trace(c, start, end, col, width) {
  c.beginPath()
  c.moveTo(start, sample(start))
  for (let i = floor(start) + 1; i < end; i++) c.lineTo(i, profile[i - 74])
  c.lineTo(end, sample(end))
  c.strokeStyle = col
  c.lineWidth = width
  c.stroke()
}
function trail(c, time, aod) {
  c.save()
  c.lineCap = 'round'
  c.lineJoin = 'round'
  if (aod) {
    for (const [x, y, pts] of [
      [240, 146, [237, 170, 240, 185, 232, 210]],
      [240, 146, [245, 166, 257, 185, 260, 210, 276, 244]],
      [213, 172, [208, 200, 193, 215, 185, 239, 166, 263]],
      [177, 201, [165, 226, 165, 238, 150, 258]],
      [112, 229, [118, 251, 116, 275]],
      [305, 221, [323, 244, 324, 261, 338, 285]],
      [341, 235, [337, 262]],
    ]) {
      const g = grad(c, x, y, x, pts[pts.length - 1], '#607769', '#0b1916')
      c.beginPath()
      c.moveTo(x, sample(x))
      for (let j = 0; j < pts.length; j += 2) c.lineTo(pts[j], pts[j + 1])
      c.strokeStyle = g
      c.lineWidth = 1.35
      c.stroke()
    }
    trace(c, 74, 406, '#709284', 1.95)
    c.restore()
    return
  }
  const { x, y, sec, forward } = walker(time)
  const u = forward ? 74 : x,
    v = forward ? x : 406
  trace(c, 74, 406, '#071110af', 4.5)
  trace(c, 74, 406, '#d6e0d9', 1.9)
  trace(c, u, v, '#550a0a', 4.2)
  trace(c, u, v, red, 3.25)
  for (let i = 0; i <= 6; i++) {
    const t = walker(i * 10).x,
      b = sample(t)
    disc(c, t, b, i === 3 ? 5.4 : 3.8, '#131916')
    disc(c, t, b, i === 3 ? 3.8 : 2.5, t >= u && t <= v ? red : '#f7f7f3')
  }
  // The minute boundary swaps direction. Clear the previous traverse softly.
  if (sec < 0.8)
    shade(c, 1 - ramp(sec, 0, 0.8), () => trace(c, forward ? x : 74, forward ? 406 : x, red, 3))

  lettering(c, two(floor(sec)), 240, 346, 26, '#fafdfa', { face: 'strong', width: 49 })
  radial(c, 240, 370, forward ? 0 : PI, () => {
    poly(c, [-13, -1.7, 4, -1.7, 4, -5.3, 14, 0, 4, 5.3, 4, 1.7, -13, 1.7], '#ff5449')
  })
  c.restore()
}
function hand(c, time, short, aod, layer = "all") {
  const a = (tau * time) / (short ? 43200 : 3600),
    h = short ? 136 : 202,
    b = short ? 10 : 6.6
  const tail = aod ? 1 : 10
  const shape = [-4, tail, -b, -37, -b + 0.65, -h + 12, 0, -h, b - 0.65, -h + 12, b, -37, 4, tail]
  if (aod) {
    radial(c, 240, 240, a, () => {
      poly(c, shape, '#000', 5)
      poly(c, shape, '#000')
      poly(c, shape, '#dce5e2', 2.7)
      line(c, 0, -h + 12, 0, -h + 36, '#ecf4f2', short ? 6 : 4)
    })
    return
  }
  for (let k = 0; k < 4; k++)
    if (layer === "all" || layer === "shadow" + k) radial(c, 241 + k * 0.8, 242 + k * 1.7, a, () => poly(c, shape, '#00000040', k * 1.6 + 1))
  if (layer !== "all" && layer !== "foreground") return
  radial(c, 240, 240, a, () => {
    poly(c, shape, '#000600', 3.2)
    poly(
      c,
      shape,
      grad(c, -b, 0, b, 0, '#ffffff', '#b8c2c5', '#e8eded', '#fbfdfb', '#717f7f', '#3a4241', '#d5dad8'),
    )
    poly(c, [-b + 0.65, -h + 12, 0, -h, 0, -h + 12], '#fafbf5')
    poly(c, [b - 0.65, -h + 12, 0, -h, 0, -h + 12], '#93a0a5')
    const w = b - 3.65
    poly(c, [-w, -39, -w + 0.4, -h + 13, 0, -h + 7, w - 0.4, -h + 13, w, -39], '#142020', 1.7)
    poly(c, [-w, -39, -w + 0.4, -h + 13, 0, -h + 7, w - 0.4, -h + 13, w, -39], '#f8fff4')
    poly(c, [-w + 1, -34, -2.1, -4, 2.1, -4, w - 1, -34], '#19201e')
  })
}
function hands(c, time, aod, layer = "all") {
  if (layer === "all") { hand(c, time, true, aod); hand(c, time, false, aod) }
  if (aod) {
    disc(c, 240, 240, 10, '#000')
    disc(c, 240, 240, 8, '#c4cecb', 2)
    return
  }
  disc(c, 240, 241, 14, '#030806')
  disc(c, 240, 240, 12.6, metal(c, 240, 240, 11))
  disc(c, 240, 240, 8.4, '#1c2223')
  disc(c, 240, 240, 6.5, grad(c, 236, 235, 244, 246, '#ff6555', '#fe2319', '#a71210'))
  disc(c, 240, 240, 2.6, '#1c2223')
}
const cache = new Map()
function surface(n) {
  let tile = typeof document === 'undefined' ? createCanvas(n, n) : document.createElement('canvas')
  tile.width = n
  tile.height = n
  return tile
}
function draw(c, n, state = {}) {
  const { ambient = 0, video = false, time = times.HighPass } = state
  const aod = !!ambient
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#111315'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  const key = n + '-' + aod
  if (!cache.has(key)) {
    let layer = surface(n),
      p = layer.getContext('2d')
    p.scale(n / 480, n / 480)
    dial(p, aod)
    cache.set(key, layer)
  }
  c.drawImage(cache.get(key), 0, 0, 480, 480)
  trail(c, time, aod)
  shade(c, aod ? 1 : 1 - 0.86 * (state.reveal || 0), () =>
    hands(c, aod ? floor(time / 60) * 60 : time, aod),
  )
  if (!aod) {
    const { x, y } = walker(time)
    disc(c, x, y, 10, '#020505ba')
    disc(c, x, y, 8.1, '#fff')
    disc(c, x, y, 5.7, red)
  }
  c.restore()
}
function story(face, t) {
  const time = times.HighPass - 20.4 + t + 22.5 * ramp(t, 3.25, 8) + 23 * ramp(t, 11.3, 15)
  return { time, video: true }
}
module.exports = { init, draw, times, story, walker, dial, hand, hands, trail, trace, sample, disc, lettering, poly }
