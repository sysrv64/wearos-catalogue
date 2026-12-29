// All coordinates are in the logical 480-unit dial.
const { createCanvas, Path2D } = require('@napi-rs/canvas')
const letters = require('./letters.json')
const { sin, cos, PI, min, max, abs, floor, exp, pow } = Math
const clamp = (n) => max(0, min(n, 1))
const ramp = (x, a, b) => {
  const t = clamp((x - a) / (b - a))
  return t * t * (3 - 2 * t)
}
const two = (n) => String(n).padStart(2, '0')
const mix = (a, b, t) =>
  '#' +
  [1, 3, 5]
    .map((i) =>
      Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t)
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')
const glyph = [
  'M35 0 C59 0 69 19 69 50 C69 81 59 100 35 100 C11 100 1 81 1 50 C1 19 11 0 35 0 Z',
  'M8 23 L39 2 L39 99',
  'M3 12 C12 5 24 0 38 0 C56 0 66 9 66 24 C66 44 47 60 4 97 H70',
  'M4 8 C14 3 24 0 36 0 C54 0 66 7 66 22 C66 37 55 46 33 47 L20 47 M33 47 C58 47 69 56 69 72 C69 90 55 100 35 100 C22 100 11 97 1 91',
  'M54 99 V2 H51 L0 72 H75',
  'M67 2 H9 L7 45 Q19 41 31 41 C54 41 68 51 68 69 C68 88 54 100 34 100 Q16 100 2 92',
  'M63 4 Q56 0 45 0 C17 0 2 21 2 56 C2 84 15 100 36 100 C56 100 69 87 69 68 C69 50 58 38 38 38 Q16 38 2 55',
  'M1 2 H68 L23 99',
  'M35 47 C13 40 5 33 5 21 C5 8 17 0 35 0 C53 0 65 8 65 21 C65 33 57 40 35 47 C12 54 1 63 1 76 C1 92 15 100 35 100 C55 100 69 92 69 76 C69 63 58 54 35 47 Z',
  'M7 96 Q14 100 25 100 C53 100 68 79 68 44 C68 16 55 0 34 0 C14 0 1 13 1 32 C1 50 12 62 32 62 Q54 62 68 45',
].map((d) => new Path2D(d))
const datePaths = {}
function caption(c, text, x, y, h) {
  const f = letters.regular,
    items = [...text].map((ch) => f[ch]),
    track = 105
  const w = items.reduce((s, v) => s + v[2] + track, 0) - track
  const k = min(h / f.H[1][3], 164 / w)
  c.save()
  c.translate(x - w * k * 0.5, y + h / 2)
  c.scale(k, -k)
  for (let [d, box, adv] of items) {
    if (d) c.fill((datePaths[d] ??= new Path2D(d)))
    c.translate(adv + track, 0)
  }
  c.restore()
}
function gradient(g, st) {
  for (let [k, col] of st) g.addColorStop(k, col)
  return g
}
function mist(c, x, y, rx, ry, angle, col, alpha) {
  c.save()
  c.translate(x, y)
  c.rotate(angle)
  c.scale(rx, ry)
  c.globalAlpha *= alpha
  c.fillStyle = gradient(c.createRadialGradient(0, 0, 0, 0, 0, 1), [
    [0, col],
    [0.36, col + '89'],
    [0.69, col + '2d'],
    [1, col + '00'],
  ])
  c.fillRect(-1, -1, 2, 2)
  c.restore()
}
const palettes = [
  ['#12051d', '#5a117b', '#e800a9', '#8334ff', '#21b6ff', '#ff8619', '#f5eaff', '#ecbaff'],
  ['#051627', '#112767', '#0662ff', '#0092fd', '#60ffe2', '#9dffe2', '#edfcff', '#a1eaff'],
  ['#170617', '#500822', '#e10936', '#e83770', '#ce5efe', '#ffbe3c', '#fff7ec', '#ffccc8'],
]
const pointAt = (b) => [345 + 28 * sin(PI * b), 338 - 199 * b]
function waves(c, phase, battery, p, aod, detail) {
  const [bg, haze, red, violet, blue, gold] = p
  const [x, y] = pointAt(battery)
  const a = sin(phase),
    b = cos(phase),
    d = sin(phase * 2 + 0.9)
  const dy = y - 202
  c.save()
  c.globalCompositeOperation = 'screen'
  if (!aod) {
    mist(c, 222, 490, 322, 146, -0.12, haze, 0.98)
    mist(c, 350, 48, 315, 132, 0.32, haze, 0.32)
    mist(c, 333, 288, 290, 109, -1.01, violet, 0.16)
    mist(c, x, y, 177, 71, -1.04, red, 0.34)
    mist(c, 292, 368, 206, 47, -0.52, red, 0.32)
    mist(c, 160, 405, 140, 18, -0.085, red, 0.19)
  }
  // Families of cubic paths. Each strip folds over itself where its
  // control points exchange order. The warm fold follows the charge.
  function thread(id, t) {
    c.beginPath()
    if (id === 0) {
      c.moveTo(-30, 328 + 73 * t + 18 * b)
      c.bezierCurveTo(
        80,
        433 - 34 * t + 10 * a,
        228 + 50 * t,
        465 + 14 * a - 64 * t,
        320 + 30 * t,
        325 + dy * 0.33 + 23 * t,
      )
      c.bezierCurveTo(
        377 - 23 * t + 16 * b,
        195 + dy - 40 * t,
        x - 7 + 29 * t,
        y + 14 * t,
        x + 8 * t,
        y - 17 * t,
      )
      c.bezierCurveTo(x + 15 - 40 * t, y - 49 + 12 * b, 362 + 185 * t, 108 - 51 * t, 509, -31 + 119 * t)
    } else if (id === 1) {
      c.moveTo(-18, 434 + 22 * t)
      c.bezierCurveTo(
        112,
        370 + 98 * t,
        294 + 26 * a,
        454 - 116 * t,
        351 - 10 * t,
        275 + dy * 0.58 - 25 * t,
      )
      c.bezierCurveTo(
        410 - 78 * t,
        103 + dy + 27 * t,
        466 + 98 * a,
        215 + dy + 104 * t,
        535,
        76 - 142 * t,
      )
    } else if (id === 2) {
      c.moveTo(29, 510)
      c.bezierCurveTo(143, 364 + 60 * t, 379 + 68 * t, 410 - 37 * t, x - 4, y + 19 * t)
      c.bezierCurveTo(x - 57 * t + 4, y - 69, 315 + 158 * t + 19 * a, 128 + 58 * t, 492, -66)
    } else if (id === 3) {
      c.moveTo(48, 486 + 32 * t)
      c.bezierCurveTo(210 + 88 * t, 345 + 37 * d, 331 - 25 * t, 357 + dy * 0.6 + 70 * t, x + 15 * t, y)
      c.bezierCurveTo(
        x + 43 * t,
        y - 89 + 17 * b,
        284 + 178 * t,
        180 + dy * 0.8 + 12 * d,
        505,
        30 + 30 * b,
      )
    } else if (id === 4) {
      c.moveTo(88, 481 - 15 * t)
      c.bezierCurveTo(
        327 + 38 * t,
        411 + dy * 0.35,
        x - 66 * t - 23,
        y + 60 + 13 * b,
        x + 22 * t,
        y - 6 * t,
      )
      c.bezierCurveTo(
        x + 41 + 6 * a + 10 * t,
        y - 74 + 6 * b,
        x + 40 + 20 * t,
        y - 19,
        x - 4 - 8 * t,
        y + 8,
      )
      c.bezierCurveTo(x - 46, y + 39, x - 46 + 10 * d, y + 98, 271 + 74 * t, 507)
    } else {
      c.moveTo(-29, 367 + 34 * t)
      c.bezierCurveTo(147, 468 + 37 * t + 17 * d, 295, 398 + 30 * t, x, y)
      c.bezierCurveTo(x + 74, y - 122 + 64 * t, 451, 238 + 89 * t + dy, 530, 83 + 61 * t)
    }
  }
  function stroke(id, t, col, w, strength) {
    thread(id, t)
    c.strokeStyle = col
    c.globalAlpha = clamp(strength * (aod ? aod : 1))
    c.lineWidth = w
    c.stroke()
  }
  const tone = (color, light) =>
    gradient(c.createLinearGradient(0, 419, 0, 0), [
      [0, color + '76'],
      [0.26, color],
      [0.56, light],
      [0.8, color + 'ab'],
      [1, color + '00'],
    ])
  const rose = tone(red, violet),
    cool = tone(violet, blue)
  const warm = gradient(c.createRadialGradient(x, y, 0, x, y, 121), [
    [0, '#fff8cf'],
    [0.37, gold],
    [0.65, red + '32'],
    [1, red + '00'],
  ])
  if (aod) {
    stroke(0, 0, rose, 2.05, 0.59)
    stroke(1, 0.18, cool, 1.54, 0.62)
    stroke(4, 0, warm, 2.2, 0.79)
  } else {
    function silk(id, col, spread, intensity, center = 0) {
      const n = detail
      for (let i = 0; i <= n; i++) {
        let u = i / n,
          f = (1 - u) ** 2
        stroke(id, center + u * spread, col, 1.6, (intensity * (0.22 + f) * 20) / n)
      }
      stroke(id, center, col, 0.95, intensity * 2.4)
    }
    silk(1, rose, 0.92, 0.095)
    silk(1, cool, -0.57, 0.12)
    silk(2, rose, 1.12, 0.23)
    silk(2, cool, -0.58, 0.092)
    silk(3, rose, -1.05, 0.148, 0.45)
    silk(0, rose, 0.98, 0.32)
    silk(0, cool, -0.38, 0.155)
    silk(0, rose, -0.93, 0.058, -0.11)
    silk(5, cool, 0.63, 0.155)
    silk(5, rose, -0.72, 0.077, -0.15)
    silk(4, warm, 0.46, 0.28)
    stroke(4, 0, warm, 1.15, 0.71)
    c.globalAlpha = 1
    mist(c, x + 9, y - 12, 71, 13, -0.98, gold, 0.36)
    mist(c, x, y, 51, 25, -1.24, violet, 0.37)
  }
  c.restore()
}
function draw(
  c,
  n,
  { time = 38100, battery = 0.72, ambient = 0, theme = 0, date = 'MON 28 DEC', detail = 72 } = {},
) {
  const p = palettes[theme]
  c.save()
  c.clearRect(0, 0, n, n)
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, 2 * PI)
  c.clip()
  c.fillStyle = '#000000'
  c.fillRect(0, 0, 480, 480)
  if (ambient < 1) {
    c.fillStyle = gradient(c.createLinearGradient(0, 0, 100, 480), [
      [0, p[0]],
      [0.45, '#05030a'],
      [1, p[0]],
    ])
    c.fillRect(0, 0, 480, 480)
    waves(c, (time * PI) / 30, battery, p, false, detail)
    c.fillStyle = 'rgba(0,0,0,' + ambient + ')'
    c.fillRect(0, 0, 480, 480)
  }
  if (ambient > 0) waves(c, 0, battery, p, ambient, detail)
  const hour = two(floor(time / 3600) % 24),
    minute = two(floor(time / 60) % 60)
  const center = 179
  c.strokeStyle = gradient(c.createLinearGradient(0, 78, 0, 329), [
    [0, mix(p[6], '#c7bdce', ambient)],
    [0.5, mix('#ffffff', '#c7bdce', ambient)],
    [1, mix(p[7], '#c7bdce', ambient)],
  ])
  c.lineWidth = 7.05 - 2 * ambient
  c.lineJoin = 'round'
  c.lineCap = 'butt'
  for (let i = 0; i < 4; i++) {
    c.save()
    c.translate(center - 84 + (i % 2) * 94, 87 + 120 * floor(i / 2))
    c.scale(1.06, 1.01)
    const digit = (hour + minute)[i]
    if (digit === '1') c.translate(6, 0)
    c.stroke(glyph[digit])
    c.restore()
  }
  c.fillStyle = mix(p[6], '#a69bad', ambient)
  caption(c, date, center, 340, 15)
  c.restore()
}
// Show a charge sweep, a minute change, and ambient mode.
function story(t) {
  const battery = 0.72 - 0.61 * ramp(t, 2.0, 6) + 0.89 * ramp(t, 6.5, 11) - 0.28 * ramp(t, 11.2, 13.4)
  return { time: 38150 + t, ambient: 1 - ramp(t, 0.4, 1.6) + ramp(t, 13.4, 14.6), battery, detail: 34 }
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
  draw(cv.getContext('2d'), n, { ...state, detail: 52 })
  fs.writeFileSync(name,cv.toBuffer('image/png'))
}
if (!isMainThread && require('node:worker_threads').workerData === 'frames') {
  parentPort.on('message', ({ t, n }) => {
    const pixels = Uint8Array.from(raw(story(t), n))
    parentPort.postMessage(pixels, [pixels.buffer])
  })
}
async function movie() {
  const fps = 30,
    frames = 15 * fps,
    size = 1080,
    chunk = 6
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
    'Overtone.mp4',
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
    Azure: { theme: 1 },
    'Azure-AOD': { theme: 1, ambient: 1 },
    Crimson: { theme: 2 },
    'Crimson-AOD': { theme: 2, ambient: 1 },
    Low: { battery: 0.1 },
    Full: { battery: 1 },
  })) {
    await still(state, 'Overtone-' + name + '.png')
    console.log(name)
  }
}
module.exports = { draw, story, pointAt }
if (isMainThread && require.main === module)
  main().catch((e) => {
    console.error(e)
    process.exitCode = 1
  })
