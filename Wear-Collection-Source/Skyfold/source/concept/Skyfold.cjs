// Skyfold. 480 logical units. Static and animated views share one drawing routine.
const { createCanvas, Path2D, loadImage } = require('@napi-rs/canvas')
const letters = require('./letters.json')
const { sin, cos, PI, max, min, abs, floor, round, pow } = Math
const clamp = (x) => min(1, max(0, x))
const ramp = (t, a, b) => {
  const x = clamp((t - a) / (b - a))
  return x * x * (3 - 2 * x)
}
const two = (n) => String(n).padStart(2, '0')
let cloud
function setCloud(img) {
  cloud = img
}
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
const weather = [
  {
    name: 'Partly cloudy',
    temp: 8,
    sky: ['#061728', '#164475', '#5DA8C9', '#FFDAA0'],
    hill: ['#708BA0', '#3B596F', '#233E56', '#0B2437', '#06121D'],
  },
  {
    name: 'Rain showers',
    temp: 5,
    sky: ['#091322', '#273C56', '#567187', '#B5C6CE'],
    hill: ['#718597', '#4C6278', '#2E4358', '#182C40', '#0B1722'],
  },
  {
    name: 'Clear night',
    temp: -2,
    sky: ['#040A1C', '#102041', '#344478', '#BB91A6'],
    hill: ['#595784', '#3E416B', '#1C3051', '#14223D', '#091222'],
  },
]
function rand(i) {
  const u = sin(i * 456.781 + 87.33) * 43758.5453
  return u - floor(u)
}
function ridge(x, k) {
  const a = x / 480
  const xs = [
    [274, 293, 275, 295, 316, 319, 301, 255, 274],
    [283, 266, 317, 299, 332, 324, 297, 311, 261],
    [296, 310, 302, 343, 347, 333, 328, 288, 298],
    [317, 324, 343, 356, 361, 355, 329, 330, 310],
    [322, 350, 359, 377, 382, 367, 354, 341, 327],
  ][k]
  const i = min(7, floor(a * 8)),
    s = a * 8 - i
  let y = xs[i] * (1 - s) + xs[i + 1] * s
  for (let j = 0; j < 7; j++) {
    const u = (x * (1 << j)) / 27 + 71 * k,
      z = floor(u)
    y += 19 * pow(0.53, j) * (rand(z + j * 19) * (1 - u + z) + rand(z + 1 + j * 19) * (u - z) - 0.5)
  }
  return y
}
const peaks = []
function hills(c, w) {
  for (let k = 0; k < 5; k++) {
    if (!peaks[k]) {
      let p = new Path2D()
      p.moveTo(0, 481)
      for (let i = 0; i <= 960; i++) p.lineTo(i / 2, ridge(i / 2, k))
      p.lineTo(481, 481)
      p.closePath()
      peaks[k] = p
    }
    c.fillStyle = vert(c, 268 + 15 * k, 355 + k * 12, [
      [0, w.hill[k]],
      [1, w.hill[min(4, k + 1)]],
    ])
    c.fill(peaks[k])
  }
}
function sky(c, kind) {
  const w = weather[kind]
  box(
    c,
    -1,
    -1,
    482,
    482,
    0,
    vert(c, 0, 335, [
      [0, w.sky[0]],
      [0.44, w.sky[1]],
      [0.78, w.sky[2]],
      [1, w.sky[3]],
    ]),
  )
  if (kind === 2)
    for (let i = 1; i <= 110; i++)
      if (Math.abs(rand(700 + i) * 250 - 65) > 15)
        disc(c, rand(i) * 480, rand(700 + i) * 250, 0.24 + rand(i + 111) * 0.85, '#c6e6ff9e')
  if (kind === 0) {
    disc(
      c,
      185,
      311,
      224,
      rad(c, 185, 311, 224, [
        [0, '#fff9c5'],
        [0.5, '#ffdec194'],
        [1, '#ffe9b600'],
      ]),
    )
  }
  hills(c, w)
  box(
    c,
    0,
    316,
    480,
    172,
    0,
    vert(c, 316, 461, [
      [0, '#02091900'],
      [0.55, '#01081463'],
      [1, '#01060ec7'],
    ]),
  )
}
function fog(c, x, y, w, h, a = 1) {
  shade(c, a, () => c.drawImage(cloud, x - w / 2, y - h / 2, w, h))
}
function sun(c, x, y, r) {
  disc(
    c,
    x,
    y,
    r * 2,
    rad(c, x, y, r * 2, [
      [0, '#fff8ba'],
      [0.47, '#ffe196e5'],
      [0.63, '#ffb64356'],
      [1, '#ffcf6400'],
    ]),
  )
  disc(
    c,
    x,
    y,
    r,
    rad(c, x - 6, y - 14, r * 1.45, [
      [0, '#fffaca'],
      [0.38, '#ffe077'],
      [0.73, '#ffae16'],
      [1, '#ff8022'],
    ]),
  )
  disc(c, x, y, r - 1, '#fffada', 1.8)
}
function rain(c, t) {
  for (let i = 0; i < 172; i++) {
    const a = rand(i + 87),
      x = rand(i + 12) * 515,
      y = (rand(i) * 480 + t * (94 + a * 150)) % 480
    if (y < 235 || y > 362) continue
    const k = clamp((y - 244) / 40) * clamp((358 - y) / 27)
    line(
      c,
      x - y * 0.08,
      y,
      x - y * 0.08 - 2,
      y + 8 * a + 5,
      'rgba(199,233,255,' + k * (a * 0.6) + ')',
      0.7 + a * 0.6,
    )
  }
}
function scene(c, kind, t, label) {
  const d = sin((t * PI) / 8) * 5
  if (kind === 0) {
    sun(c, 222, 281, 44)
    fog(c, 179 + d * 0.4, 304, 95, 46, 0.94)
    fog(c, 268 + d, 302, 159, 79)
  } else if (kind === 1) {
    fog(c, 211 - d, 291, 152, 82, 0.78)
    fog(c, 259 + d, 279, 171, 82, 0.95)
    fog(c, 237 - d, 300, 136, 56, 0.65)
    rain(c, t)
  } else {
    disc(
      c,
      238,
      282,
      76,
      rad(c, 238, 282, 76, [
        [0, '#d9f2ffab'],
        [1, '#c0ebff00'],
      ]),
    )
    disc(
      c,
      238,
      281,
      38,
      rad(c, 230, 266, 57, [
        [0, '#ffffff'],
        [1, '#91aacb'],
      ]),
    )
    for (let i = 0; i < 75; i++) {
      const a = i * 5,
        r = Math.sqrt(rand(i)) * 31
      disc(c, 238 + r * sin(a), 281 + r * cos(a), 0.35 + rand(i + 6) * 5, '#5c749912')
    }
    fog(c, 268 + d, 312, 136, 53, 0.83)
  }
}
function info(c, kind, label, ambient) {
  const w = weather[kind],
    ink = ambient ? '#a5b8cb' : '#ffffff'
  lettering(c, w.temp + '°', 185, 387, 51, ink, { track: -62, width: 88 })
  line(c, 238, 362, 238, 412, '#ffffff73', 1)
  lettering(c, label, 257, 373, 17.5, ink, { align: -1, width: 104, track: 32 })
  lettering(c, w.name, 257, 400, 13.4, ambient ? '#8394a4' : '#c7d8e8', { align: -1, width: 115 })
}
const cy = 182,
  W = 182,
  H = 160
function digits(c, n, color, thin = false) {
  lettering(c, two(n), 0, -1, 114, color, {
    face: thin ? 'regular' : 'bold',
    track: -62,
    scale: 0.91,
    width: 158,
  })
}
function tile(c, n) {
  box(
    c,
    -W / 2,
    -H / 2,
    W,
    H,
    14,
    vert(c, -80, 80, [
      [0, '#ffffff'],
      [0.38, '#f3f4f3'],
      [0.493, '#d3d7da'],
      [0.501, '#fefefe'],
      [0.79, '#ebeeef'],
      [1, '#c7cdd2'],
    ]),
  )
  box(c, -W / 2 + 1, -H / 2 + 1, W - 2, H - 2, 13, '#ffffffb0', 1.45)
  const col = (k) =>
    vert(c, 118 / k, 0, [
      [0, '#757b80'],
      [0.21, '#25292c'],
      [0.483, '#0b0f13'],
      [0.5, '#42484d'],
      [0.61, '#17191c'],
      [1, '#050608'],
    ])
  digits(c, n, col)
}
function half(c, n, side, stretch = 1, dim = 0) {
  if (stretch < 0.002) return
  c.save()
  c.scale(1 + 0.036 * (1 - stretch), stretch)
  c.beginPath()
  c.rect(-96, side < 0 ? -84 : 0, 192, 84)
  c.clip()
  tile(c, n)
  if (dim) box(c, -W / 2, -80, W, 160, 14, 'rgba(0,7,17,' + dim + ')')
  c.restore()
}
// Pivot about the physical split. Cosine foreshortening hides the outgoing
// upper half edge-on before the underside of the new leaf becomes visible.
function card(c, x, from, to, f) {
  c.save()
  c.translate(x, cy)
  c.shadowColor = '#001020ba'
  c.shadowBlur = 14 * c.getTransform().a
  c.shadowOffsetY = 6 * c.getTransform().a
  box(c, -92, -80, 184, 166, 14, '#182433')
  c.shadowColor = 'transparent'
  c.shadowBlur = 0
  c.shadowOffsetY = 0
  for (let j = 2; j > 0; j--) {
    box(c, -90, -80 + j * 2.8, 180, 160, 14, '#f1f3f4')
    box(c, -90, -80 + j * 2.8, 180, 160, 14, '#77818a', 1)
  }
  if (from === to || f >= 1) tile(c, to)
  else {
    const z = cos(f * PI)
    half(c, to, -1, 1, 0.35 * max(0, z))
    half(c, from, 1, 1, 0.5 * (1 - abs(z)))
    if (z > 0) half(c, from, -1, z, 0.21 * (1 - z))
    else half(c, to, 1, -z, 0.32 * (1 + z))
  }
  line(c, -91, 1.6, 91, 1.6, '#ffffffd6', 1)
  line(c, -91, 0, 91, 0, '#020b15d6', 1.8)
  for (const sign of [-1, 1]) {
    box(c, sign * 88 - 3, -8, 6, 16, 2, '#0c141e')
    box(
      c,
      sign * 88 - 2,
      -7,
      4,
      14,
      1,
      vert(c, -7, 7, [
        [0, '#737a80'],
        [0.45, '#e1e5e7'],
        [0.6, '#9da4a9'],
        [1, '#555d60'],
      ]),
    )
  }
  c.restore()
}
function timeParts(t) {
  t = (t + 86400) % 86400
  return [floor(t / 3600) % 24, floor(t / 60) % 60]
}
function ambientScene(c, date, kind, label, parts) {
  const ink = '#bbccd9'
  lettering(c, date, 240, 65, 17, '#889cb0', { track: 188 })
  for (let i = 0; i < 2; i++) {
    c.save()
    c.translate(i ? 338 : 142, cy)
    box(c, -91, -80, 182, 160, 14, '#314355', 1.65)
    digits(c, parts[i], ink, true)
    box(c, -91, -2, 182, 4, 0, '#000000')
    line(c, -91, 0, 91, 0, '#2e4051', 1)
    for (let side of [-1, 1]) box(c, side * 89 - 2, -6, 4, 12, 1, '#6b7c8f')
    c.restore()
  }
  c.save()
  c.lineWidth = 1.7
  c.strokeStyle = '#3a5871'
  c.beginPath()
  for (let i = 20; i <= 460; i += 2) c.lineTo(i, 297 + (ridge(i, 2) - 298) * 0.74)
  c.stroke()
  c.restore()
  box(c, 183, 253, 114, 74, 24, 'black')
  if (kind === 0) disc(c, 227, 281, 27, '#e7ad56', 3.25)
  if (kind === 2) {
    disc(c, 235, 285, 25, '#b0c7de', 3)
    disc(c, 248, 276, 24, 'black')
  }
  c.save()
  c.translate(242 + (kind === 1 ? 0 : 12), kind === 1 ? 292 : 304)
  const sym = new Path2D('M-29 13C-46 13 -46 -12 -27 -12 C-21 -34 10 -37 15 -13C38 -18 43 13 23 13Z')
  c.fillStyle = '#000'
  c.fill(sym)
  c.strokeStyle = ink
  c.lineWidth = 3.1
  c.stroke(sym)
  if (kind === 1) for (let x of [-17, -1, 15]) line(c, x, 20, x - 5, 32, '#75bde3', 3)
  c.restore()
  info(c, kind, label, true)
}
// A full scene is also a split flap. Keep the entire digit area clear.
// Above the weather hinge, the clock continues independently.
function paint(c, state, forecast) {
  const { kind, upcoming, time, date, motion, city } = state
  const k = forecast ? upcoming : kind
  const parts = timeParts(time),
    old = timeParts(time - 1),
    s = time % 60
  sky(c, k)
  lettering(c, date, 240, 65, 17, '#f0f7ff', { track: 188 })
  for (let i = 0; i < 2; i++) {
    const delay = i === 0 ? 0.085 : 0
    const f = motion ? ramp(s, delay, delay + 0.64) : 1
    card(c, i ? 338 : 142, old[i], parts[i], f)
  }
  scene(c, k, motion ? time : 10)
  info(c, k, forecast ? 'IN 3 HRS' : city, false)
}
function layer(state, n, forecast) {
  const buf = createCanvas(n, n),
    c = buf.getContext('2d')
  c.scale(n / 480, n / 480)
  paint(c, state, forecast)
  return buf
}
function slice(c, buf, top, bottom, dest, height) {
  if (height <= 0.01) return
  const r = buf.width / 480
  c.drawImage(buf, 0, top * r, buf.width, (bottom - top) * r, 0, dest, 480, height)
}
function flipScene(c, state, n, f) {
  const a = layer(state, n, false),
    b = layer(state, n, true)
  const start = 269,
    axis = 352,
    end = 435,
    z = cos(f * PI),
    len = axis - start,
    h = len * abs(z)
  // Cross-fade the sky beyond the edges of the physical leaf.
  c.drawImage(a, 0, 0, 480, 480)
  shade(c, ramp(f, 0, 0.44), () => slice(c, b, 0, start, 0, start))
  shade(c, f, () => slice(c, b, end, 480, end, 480 - end))
  slice(c, b, start, axis, start, len)
  box(c, 0, start, 480, len, 0, 'rgba(3,10,18,' + 0.53 * max(z, 0) + ')')
  box(c, 0, axis, 480, len, 0, 'rgba(3,10,18,' + 0.48 * (1 - abs(z)) + ')')
  const edge = z > 0 ? axis - h : axis
  if (z > 0) slice(c, a, start, axis, edge, h)
  else slice(c, b, axis, end, axis, h)
  box(c, 0, edge, 480, h, 0, 'rgba(2,12,20,' + 0.27 * (1 - abs(z)) + ')')
  shade(c, sin(PI * f), () => {
    line(c, 0, axis, 480, axis, '#020711', 2.8)
    line(c, 0, axis - z * len, 480, axis - z * len, '#e0eaf5', 1.3)
  })
}
function draw(c, n, opt = {}) {
  const state = {
    time: 36490,
    date: 'MON 28 DEC',
    city: 'Almaty',
    kind: 0,
    ambient: 0,
    forecast: 0,
    motion: false,
    ...opt,
  }
  const { time, date, city, kind, ambient, forecast } = state
  state.upcoming ??= (kind + 1) % 3
  c.save()
  c.clearRect(0, 0, n, n)
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, 2 * PI)
  c.clip()
  box(c, 0, 0, 480, 480, 0, '#000')
  if (ambient < 1) {
    if (forecast > 0 && forecast < 1) flipScene(c, state, n, forecast)
    else paint(c, state, forecast === 1)
    if (ambient > 0) box(c, 0, 0, 480, 480, 0, 'rgba(0,0,0,' + ambient + ')')
  }
  shade(c, ambient, () => ambientScene(c, date, kind, city, timeParts(time)))
  c.restore()
}
function story(t) {
  return {
    time: 39597 + t,
    motion: true,
    ambient: 1 - ramp(t, 0.3, 1.18) + ramp(t, 13.15, 14.26),
    forecast: ramp(t, 5.35, 6.35) - ramp(t, 10.45, 11.45),
  }
}
const { spawn } = require('node:child_process')
const fs = require('node:fs')

const { once } = require('node:events')
const { Worker, isMainThread, parentPort } = require('node:worker_threads')
async function preload() {
  if (!cloud) setCloud(await loadImage(require('node:path').join(__dirname, 'cloud.png')))
}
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
    await preload()
    const pixels = Uint8Array.from(raw(story(t), n))
    parentPort.postMessage(pixels, [pixels.buffer])
  })
}
async function movie() {
  const fps = 48,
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
    'Skyfold.mp4',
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
  await preload()
  if (process.argv.includes('--video')) return movie()
  for (let [name, state] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Rain: { kind: 1 },
    'Rain-AOD': { kind: 1, ambient: 1 },
    Night: { kind: 2, time: 77110 },
    'Night-AOD': { kind: 2, time: 77110, ambient: 1 },
    Forecast: { forecast: 1 },
    Flip: story(3.26),
  })) {
    await still(state, 'Skyfold-' + name + '.png')
    console.log(name)
  }
}
module.exports = { draw, story, timeParts, preload, setCloud }
if (isMainThread && require.main === module)
  main().catch((e) => {
    console.error(e)
    process.exitCode = 1
  })
