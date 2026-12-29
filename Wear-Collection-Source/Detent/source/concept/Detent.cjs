// Detent. 480 logical units. Static and animated views share one drawing routine.
const { createCanvas, Path2D } = require('@napi-rs/canvas')
const letters = require('./letters.json')
const { sin, cos, PI, max, min, abs, floor, round, pow } = Math
const clamp = (x) => min(1, max(0, x))
const ramp = (t, a, b) => {
  const x = clamp((t - a) / (b - a))
  return x * x * (3 - 2 * x)
}
const two = (n) => String(n).padStart(2, '0')
const paths = {}
function lettering(c, text, x, y, size, color, options = {}) {
  const { face = 'regular', track = 0, width = 500, scale = 1, align = 0, outline = 0 } = options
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
function grad(g, st) {
  for (let [a, v] of st) g.addColorStop(a, v)
  return g
}
const vert = (c, a, b, st) => grad(c.createLinearGradient(0, a, 0, b), st)
const rad = (c, x, y, r, st) => grad(c.createRadialGradient(x, y, 0, x, y, r), st)
function box(c, x, y, w, h, r, col, sw = 0) {
  c.beginPath()
  c.roundRect(x, y, w, h, r)
  if (sw) {
    c.lineWidth = sw
    c.strokeStyle = col
    c.stroke()
  } else {
    c.fillStyle = col
    c.fill()
  }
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
const D = PI / 180
const palettes = [
  {
    high: '#363b40',
    low: '#0d1013',
    lume: '#ffedc9',
    ink: '#f4eee1',
    accent: '#ff561c',
    night: '#91e4cd',
  },
  {
    high: '#234661',
    low: '#071723',
    lume: '#eaf8ff',
    ink: '#eaf5fc',
    accent: '#ffb737',
    night: '#8fd9ff',
  },
  {
    high: '#39534b',
    low: '#091914',
    lume: '#fff1ca',
    ink: '#f6ead0',
    accent: '#ef793a',
    night: '#bce9af',
  },
]
const steel = ['#464b50', '#b6bfc5', '#f8f9f8', '#686f73', '#232930', '#989d9e', '#e4eaed', '#50565c']
const gold = ['#673711', '#ce8940', '#ffe8a4', '#aa632a', '#733411', '#d09048', '#ffe3a0', '#904d1e']
function band(c, x, y, u, v, set = steel) {
  return grad(
    c.createLinearGradient(x, y, u, v),
    set.map((color, i) => [i / (set.length - 1), color]),
  )
}
function metal(c, r, set = steel) {
  return band(c, -0.92 * r, -0.55 * r, 0.92 * r, 0.55 * r, set)
}
function shape(c, d, col, sw = 0) {
  const p = typeof d === 'string' ? new Path2D(d) : d
  if (sw) {
    c.strokeStyle = col
    c.lineWidth = sw
    c.stroke(p)
  } else {
    c.fillStyle = col
    c.fill(p)
  }
}
function pivot(c, x, y, a, f) {
  c.save()
  c.translate(x, y)
  c.rotate(a * D)
  f()
  c.restore()
}
function ring(c, r, w, col) {
  disc(c, 0, 0, r, col, w)
}
function shot(c, shadow, blur, y, f) {
  c.save()
  c.shadowColor = shadow
  c.shadowBlur = blur * abs(Math.hypot(c.getTransform().a, c.getTransform().b))
  c.shadowOffsetY = y * Math.hypot(c.getTransform().a, c.getTransform().b)
  f()
  c.restore()
}
function pin(c, x, y, r, a) {
  pivot(c, x, y, a, () => {
    disc(c, 0, 0, r + 1.2, '#080b0c')
    ring(c, r, 0.85, '#979da3')
    disc(c, 0, 0, r - 0.72, metal(c, r))
    ring(c, r - 1.4, 0.72, '#222930')
    line(c, -r * 0.72, 0.48, r * 0.72, 0.48, '#f8faff', r * 0.33)
    line(c, -r * 0.72, 0, r * 0.72, 0, '#12171a', r * 0.31)
  })
}
const faces = new Map()
function texture(c, n) {
  // Fine, seeded dial stipple and concentric lathe cuts.
  let seed = 972163
  function rand() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
  const k = min(n, 1600)
  const tile = createCanvas(k, k),
    ctx = tile.getContext('2d'),
    img = ctx.createImageData(k, k),
    p = img.data
  for (let i = 0; i < p.length; i += 4) {
    const a = rand() + rand() - 1
    p[i] = p[i + 1] = p[i + 2] = a > 0 ? 255 : 0
    p[i + 3] = abs(a) * (a > 0 ? 13 : 56)
  }
  ctx.putImageData(img, 0, 0)
  c.save()
  c.beginPath()
  c.arc(0, 0, 205, 0, PI * 2)
  c.clip()
  c.drawImage(tile, -206, -206, 412, 412)
  c.restore()
}
function plate(c, n, p) {
  disc(c, 0, 0, 240, '#07090a')
  ring(c, 237.5, 2, metal(c, 240))
  disc(
    c,
    0,
    0,
    207,
    rad(c, -74, -120, 323, [
      [0, '#343a40'],
      [0.68, '#161a1f'],
      [1, '#090b0f'],
    ]),
  )
  disc(
    c,
    0,
    0,
    187,
    rad(c, -81, -134, 331, [
      [0, p.high],
      [1, p.low],
    ]),
  )
  texture(c, n)
  for (let r = 189; r < 207; r += 1.7) ring(c, r, 0.6, '#ffffff15')
  ring(c, 206, 1.35, metal(c, 207))
  ring(c, 187.8, 1.1, '#05080a')
  ring(c, 186.6, 0.7, '#ffffff55')
  for (let i = 0; i < 60; i++)
    pivot(c, 0, 0, i * 6, () => {
      const major = !(i % 5)
      line(c, 0, -203, 0, major ? -190 : -195, major ? p.ink : '#abb2b6', major ? 3.35 : 1.55)
    })
  // Raised ceramic indices on bevelled steel seats.
  for (let i = 0; i < 12; i++) {
    if (i % 3 === 0) continue
    pivot(c, 0, 0, 30 * i, () => {
      shape(c, 'M-9 -181L9 -181L7 -145L-7 -145Z', '#0000009e', 3)
      shape(c, 'M-9 -181L9 -181L7 -145L-7 -145Z', band(c, -9, 0, 9, 0))
      shape(c, 'M-9 -181L9 -181L5 -177L-5 -177Z', i > 3 && i < 9 ? '#54575b' : '#fbfcfb')
      shape(c, 'M-5.4 -177.5L5.4 -177.5L4.2 -149L-4.2 -149Z', p.lume)
    })
  }
  for (const [label, x, y] of [
    ['12', 0, -159],
    ['3', 160, 0],
    ['9', -160, 0],
  ]) {
    const opts = { face: 'bold', scale: 1.1, track: 25 }
    lettering(c, label, x, y + 2.6, 43, '#090c0f', { ...opts, outline: 4 })
    lettering(c, label, x, y, 43, '#899197', { ...opts, outline: 2.4 })
    lettering(c, label, x, y, 43, p.lume, opts)
  }
  lettering(c, 'DETENT', 0, -87, 13, p.ink, { face: 'bold', track: 225, scale: 1.17 })
  lettering(c, 'CAL 60', 0, -66, 9.2, '#b4bfc5', { track: 115, scale: 1.22 })
  line(c, -41, -66, -30, -66, p.accent, 1.65)
  line(c, 30, -66, 41, -66, p.accent, 1.65)
}
function dial(c, n, theme) {
  const key = n + '-' + theme
  if (!faces.has(key)) {
    if (faces.size > 4) faces.clear()
    const v = createCanvas(n, n),
      ctx = v.getContext('2d')
    ctx.scale(n / 480, n / 480)
    ctx.translate(240, 240)
    plate(ctx, n, palettes[theme])
    faces.set(key, v)
  }
  c.drawImage(faces.get(key), -240, -240, 480, 480)
}
const tooth = new Path2D('M-11.98 -226L-6.5 -222L-4.8 -211L4.8 -211L7 -222L11.98 -226Z')
const chamfer = new Path2D('M-11.98 -226L-6.5 -222L-4.8 -211L4.8 -211L7 -222L11.98 -226')
function secondsRing(c, degrees, p) {
  const chrome = metal(c, 238)
  ring(c, 229.5, 9.3, chrome)
  ring(c, 231, 4.3, '#111619ba')
  ring(c, 228, 1.1, '#292f34')
  ring(c, 224, 1.1, '#050709')
  ring(c, 234, 1, '#969799')
  for (let i = 0; i < 60; i++) {
    const a = degrees + 6 * i
    pivot(c, 0, 0, a, () => {
      const v = sin((a + 38) * D)
      shape(
        c,
        tooth,
        i ? band(c, -8, -219, 9, -222, ['#747a80', '#3b4349', '#202427', '#454c53']) : p.accent,
      )
      shape(c, chamfer, i ? 'rgba(233,240,242,' + (0.29 + 0.19 * v) + ')' : p.accent, 1.2)
      if (i) line(c, -5, -212, 4.7, -212, '#858d92', 1.2)
      else {
        shape(c, 'M-12 -233L12 -233L11 -223L0 -204L-11 -223Z', p.accent)
        line(c, -10, -232, 10, -232, '#ffcc93', 1.6)
        disc(c, 0, -224, 3.1, '#491e11')
      }
    })
  }
}
function cog(c, x, y, r, teeth, a) {
  pivot(c, x, y, a, () => {
    disc(c, 0, 0, r - 3, '#080b0f')
    for (let i = 0; i < teeth; i++)
      pivot(c, 0, 0, (i * 360) / teeth, () => box(c, -1.5, -r, 3, 5, 0.3, '#b19256'))
    ring(c, r - 5, 4.7, metal(c, r, gold))
    for (let i = 0; i < 5; i++) pivot(c, 0, 0, 72 * i, () => line(c, 0, -r + 5, 0, 0, '#997044', 3.5))
    pin(c, 0, 0, 4.6, 22)
  })
}
function mechanism(c, p, beat, lift, step) {
  c.save()
  c.translate(0, 103)
  disc(c, 0, 0, 65, '#090b0c')
  ring(c, 64, 2.2, metal(c, 65))
  ring(c, 60.8, 4.2, '#3d464d')
  ring(c, 58.9, 1.4, '#06090a')
  c.save()
  c.beginPath()
  c.arc(0, 0, 58.6, 0, 2 * PI)
  c.clip()
  disc(
    c,
    0,
    0,
    59,
    rad(c, -15, -10, 65, [
      [0, '#444950'],
      [0.75, '#15191d'],
      [1, '#060708'],
    ]),
  )
  cog(c, -38, -27, 26, 24, (step % 24) * 15)
  cog(c, 37, 27, 29, 27, (-(step % 27) * 360) / 27)
  disc(c, 0, 0, 40, '#15181dee')
  // The outer end of the spring is fixed. The inside follows the wheel.
  c.beginPath()
  for (let i = 0; i <= 245; i++) {
    const u = i / 245,
      r = 35 - 27 * u,
      a = PI * 12 * u + beat * D * u
    c.lineTo(sin(a) * r, -cos(a) * r)
  }
  c.strokeStyle = '#859098'
  c.lineWidth = 1.15
  c.stroke()
  const rim = metal(c, 49, gold)
  ring(c, 46.4, 10, '#0a0b0d')
  ring(c, 46, 7.5, rim)
  ring(c, 49.5, 0.95, '#f7d39d')
  ring(c, 42.4, 0.75, '#fbe0aa')
  pivot(c, 0, 0, beat, () => {
    for (let i = 0; i < 4; i++)
      pivot(c, 0, 0, 90 * i, () => {
        shape(c, 'M-6 0L-3.2 -39L-6 -43L6 -43L3.2 -39L6 0Z', band(c, -5, 0, 5, 0, gold))
        box(c, -6, -52, 12, 7, 1.3, band(c, -6, 0, 6, 0, gold))
        disc(c, 0, -46, 2.8, '#4d290f')
        disc(c, 0, -46, 1.65, '#fff3c8')
        disc(c, 32.5, -32.5, 1.9, '#261f16')
      })
  })
  c.restore()
  // Brushed transverse bridge, jewel and retaining screws.
  const bridge =
    'M-76 -11L-30 -8L-15 -9Q0 -26 15 -9L30 -8L76 -11L76 11L30 8L15 9Q0 26 -15 9L-30 8L-76 11Z'
  shape(c, bridge, '#080b10', 4)
  shape(c, bridge, band(c, -73, -20, 73, 20))
  shape(c, bridge, '#abb0b4', 1.2)
  shape(
    c,
    'M-75 -8L-18 -5L-18 5L-75 8Z',
    vert(c, -8, 8, [
      [0, '#4d565d'],
      [1, '#1c242b'],
    ]),
  )
  shape(
    c,
    'M75 -8L18 -5L18 5L75 8Z',
    vert(c, -8, 8, [
      [0, '#4d565d'],
      [1, '#1c242b'],
    ]),
  )
  for (let side of [-1, 1]) pin(c, side * 67, 0, 7.4, 56 * side)
  disc(c, 0, 0, 13, '#101315')
  ring(c, 9.4, 4, metal(c, 11, gold))
  disc(
    c,
    0,
    0,
    6.6,
    rad(c, -3, -3, 10, [
      [0, '#ffc1d8'],
      [0.35, '#a20a43'],
      [0.7, '#390318'],
      [1, '#fa2961'],
    ]),
  )
  disc(c, 0, 0, 2.1, '#e6cec7')
  c.restore()
}
function lever(c, lift, p) {
  // Recess in the lower plate and return spring.
  const bed = 'M-49 174Q-44 158 -26 156L10 148L24 177L25 205L-27 197Q-54 191 -49 174Z'
  shape(c, bed, '#515b60', 2)
  shape(c, bed, '#070a0e')
  const q = -24 * lift * D
  const sx = -38 + 40 * cos(q) - 19 * sin(q),
    sy = 177 + 40 * sin(q) + 19 * cos(q)
  shape(c, 'M-22 160Q-7 ' + (168 - 8 * lift) + ' ' + sx + ' ' + sy, '#c69755', 2.1)
  pin(c, 12, 174, 5, 32)

  pivot(c, -38, 177, -24 * lift, () => {
    shape(c, 'M-7 -3L13 -31L26 -28L7 2Z', band(c, -4, -16, 15, -4))
    line(c, 2, -7, 16, -26, '#262a2f', 2)
    const pawl = 'M-6 -3Q0 -14 8 -4L43 20L51 25L48 41L46 41L41 32L3 8Q-10 4 -6 -3Z'
    shape(c, pawl, '#06090a', 3)
    shape(c, pawl, band(c, 17, 4, 6, 22))
    line(c, 8, 3, 38, 24, '#1a2226', 3)
    shape(c, 'M43 31L50 31L48 41L46 41Z', band(c, 43, 0, 50, 0, gold))
    pin(c, 0, 0, 6.5, 32)
  })
}
function needle(c, angle, hour, ambient, p) {
  pivot(c, 0, 0, angle, () => {
    const h = hour ? 124 : 191,
      w = hour ? 14 : 9.4,
      b = hour ? 16 : 17
    const shapeD =
      'M0 ' +
      -h +
      'L' +
      w +
      ' ' +
      (-h + 18) +
      'L' +
      w * 0.61 +
      ' ' +
      b +
      'L0 ' +
      (b + 5) +
      'L' +
      -w * 0.61 +
      ' ' +
      b +
      'L' +
      -w +
      ' ' +
      (-h + 18) +
      'Z'
    if (!ambient) {
      shot(c, '#000000bb', 4, 4, () => shape(c, shapeD, '#070a0b', 2.6))
      shape(
        c,
        shapeD,
        band(c, -w, 0, w, 0, ['#626669', '#d8dada', '#ffffff', '#9fa4a9', '#333a40', '#93999d']),
      )
      shape(
        c,
        'M0 ' +
          (-h + 5) +
          'L' +
          (w - 3) +
          ' ' +
          (-h + 20) +
          'L' +
          w * 0.54 +
          ' -21L' +
          -w * 0.54 +
          ' -21L' +
          (3 - w) +
          ' ' +
          (-h + 20) +
          'Z',
        '#212629',
      )
    } else shape(c, shapeD, '#000', 5)
    const u = w - 4.4
    shape(
      c,
      'M0 ' +
        (-h + 8) +
        'L' +
        u +
        ' ' +
        (-h + 21) +
        'L' +
        u * 0.77 +
        ' -34L' +
        -u * 0.77 +
        ' -34L' +
        -u +
        ' ' +
        (-h + 21) +
        'Z',
      ambient ? p.night : p.lume,
    )
    if (ambient) line(c, 0, -36, 0, 0, p.night, 4)
    else {
      shape(
        c,
        'M0 ' + (-h + 8) + 'L' + u + ' ' + (-h + 21) + 'L' + u * 0.77 + ' -34L0 -34Z',
        '#54514b24',
      )
      line(c, -u * 0.66, -32, u * 0.66, -32, '#111519', 1.5)
    }
  })
}
function lume(c, p) {
  const ink = p.night
  for (let i = 0; i < 60; i++) {
    pivot(c, 0, 0, i * 6, () => {
      if (i % 5 === 0) {
        if (i % 15) shape(c, 'M-5.4 -177.5L5.4 -177.5L4.2 -149L-4.2 -149Z', ink)
        line(c, 0, -203, 0, -191, ink, 3)
      } else line(c, 0, -202, 0, -196, '#678986', 1.5)
    })
  }
  for (let [n, x, y] of [
    ['12', 0, -159],
    ['3', 160, 0],
    ['6', 0, 160],
    ['9', -160, 0],
  ]) {
    lettering(c, n, x, y, 43, ink, { face: 'bold', scale: 1.1, track: 25 })
  }
}
function drive(t) {
  const u = t - floor(t)
  const lift = ramp(u, 0.76, 0.858) - ramp(u, 0.954, 1)
  const step = floor(t) + ramp(u, 0.858, 0.954)
  return { step: step % 60, train: step, lift, beat: 72 * sin(4 * PI * u) }
}
function draw(c, n, { time = 36518.293, ambient = 0, theme = 0, zoom = 0 } = {}) {
  const p = palettes[theme]
  c.save()
  c.clearRect(0, 0, n, n)
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  c.beginPath()
  c.arc(0, 0, 240, 0, PI * 2)
  c.clip()
  const k = 1 + 1.37 * zoom
  c.scale(k, k)
  c.translate(0, -136 * zoom)
  disc(c, 0, 0, 241, '#000000')
  if (ambient < 1) {
    const { beat, lift, step, train } = drive(time)
    dial(c, n, theme)
    secondsRing(c, step * 6, p)
    lever(c, lift, p)
    mechanism(c, p, beat, lift, train)
    if (ambient > 0) disc(c, 0, 0, 242, 'rgba(0,0,0,' + ambient + ')')
  }
  shade(c, ambient, () => lume(c, p))
  const t = time - ambient * (time % 60)
  shade(c, 1 - ambient, () => {
    needle(c, t / 120, true, false, p)
    needle(c, t / 10, false, false, p)
    disc(c, 0, 0, 13.6, '#0a0c0e')
    disc(c, 0, 0, 12, metal(c, 12))
    disc(c, 0, 0, 7.7, '#14191a')
    ring(c, 6.5, 1.2, p.accent)
    disc(c, 0, 0, 3, metal(c, 3))
  })
  shade(c, ambient, () => {
    needle(c, t / 120, true, true, p)
    needle(c, t / 10, false, true, p)
    disc(c, 0, 0, 8, p.night)
    disc(c, 0, 0, 4, '#000')
  })
  c.restore()
}

// 1x time, a five-second close-up at 1/5 speed, then 1x again.
// Put the enamel tooth beside the pawl during the close-up.
function story(t) {
  const slow = min(5, max(0, t - 4.5))
  const time = 36505 + t - 0.8 * slow
  const zoom = ramp(t, 3.1, 4.65) - ramp(t, 9.65, 11.3)
  const ambient = 1 - ramp(t, 0.3, 1.25) + ramp(t, 13.3, 14.35)
  return { time, zoom, ambient }
}
const { spawn } = require('node:child_process')
const fs = require('node:fs')

const { once } = require('node:events')
const { Worker, isMainThread, parentPort } = require('node:worker_threads')
function raw(state, n) {
  const cv = createCanvas(n, n)
  draw(cv.getContext('2d'), n, state)
  return Buffer.from(cv.data())
}
async function still(state, name) {
  const n = 2400
  const cv = createCanvas(n, n)
  draw(cv.getContext('2d'), n, state)
  fs.writeFileSync(name, cv.toBuffer('image/png'))
}
if (!isMainThread && require('node:worker_threads').workerData === 'frames') {
  parentPort.on('message', async ({ t, n }) => {
    const pixels = Uint8Array.from(raw(story(t), n))
    parentPort.postMessage(pixels, [pixels.buffer])
  })
}
async function movie() {
  const fps = 60,
    frames = 15 * fps,
    size = 1080,
    chunk = 4
  const args = [
    '-hide_banner',
    '-loglevel',
    'error',
    '-y',
    '-f',
    'rawvideo',
    '-pix_fmt',
    'rgba',
    '-s',
    size + 'x' + size,
    '-framerate',
    String(fps),
    '-i',
    'pipe:0',
    '-an',
    '-vf',
    'scale=1080:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-c:v',
    'libx264',
    '-preset',
    'fast',
    '-threads',
    '4',
    '-crf',
    '14',
    '-colorspace',
    'bt709',
    '-color_primaries',
    'bt709',
    '-color_trc',
    'bt709',
    '-movflags',
    '+faststart',
    'Detent.mp4',
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  const workers = Array.from({ length: chunk }, () => new Worker(__filename, { workerData: 'frames' }))
  try {
    for (let i = 0; i < frames; i += chunk) {
      const batch = await Promise.all(
        workers.slice(0, frames - i).map(async (w, j) => {
          w.postMessage({ t: (i + j) / fps, n: size })
          return (await once(w, 'message'))[0]
        }),
      )
      for (const pixels of batch) if (!proc.stdin.write(pixels)) await once(proc.stdin, 'drain')
      if (i % 60 === 0) console.log(i, 'of', frames)
    }
  } finally {
    proc.stdin.end()
    await Promise.all(workers.map((w) => w.terminate()))
  }
  if ((await result)[0]) throw Error('FFmpeg export failed')
}
async function main() {
  if (process.argv.includes('--video')) return movie()
  for (let [name, state] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Atlantic: { theme: 1 },
    'Atlantic-AOD': { theme: 1, ambient: 1 },
    Moss: { theme: 2 },
    'Moss-AOD': { theme: 2, ambient: 1 },
    Detail: { time: 36510.293, zoom: 1 },
    Release: { time: 36509.885, zoom: 1 },
  })) {
    await still(state, 'Detent-' + name + '.png')
    console.log(name)
  }
}
module.exports = { draw, story, drive }
if (isMainThread && require.main === module)
  main().catch((e) => {
    console.error(e)
    process.exitCode = 1
  })
