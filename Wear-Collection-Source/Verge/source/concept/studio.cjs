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
const { abs, exp, sqrt, atan2 } = Math
const times = { Verge: 10 * 3600 + 8 * 60 + 31.6 }
async function init() {}
const names = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
// Angles are expressed in 60ths of a turn, starting at noon.
function sweep(time) {
  const sec = mod(time, 60),
    base = mod(floor(time / 60), 60)
  const center = base + sec / 60
  const open = (60 - sec) / 2
  return {
    sec,
    base,
    center,
    open,
    left: center - open,
    right: center + open,
    minute: base + ramp(sec, 59.84, 60),
    hour: mod(time, 43200) / 720,
  }
}
function disk(x) {
  return exp(-x * x)
}
function piece(a) {
  return a - 60 * floor((a + 30) / 60)
}
function lin(c, x, y, u, v, ...cols) {
  const g = c.createLinearGradient(x, y, u, v)
  cols.forEach((col, i) => g.addColorStop(i / (cols.length - 1), col))
  return g
}
function haze(c, x, y, r, ...cols) {
  const g = c.createRadialGradient(x, y, 0, x, y, r)
  cols.forEach((col, i) => g.addColorStop(i / (cols.length - 1), col))
  disc(c, x, y, r, g)
}
// Bake the fluting and radial fall-off only once per resolution.
const steps = 6144
let cache
function glass(n) {
  if (cache?.n === n) return cache
  const tile = typeof document === 'undefined' ? createCanvas(n, n) : document.createElement('canvas')
  tile.width = n
  tile.height = n
  const ctx = tile.getContext('2d'),
    im = ctx.createImageData(n, n)
  const angle = new Uint16Array(n * n),
    a = new Float32Array(n * n),
    b = new Float32Array(n * n),
    bloom = new Float32Array(n * n)
  const scale = 480 / n
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const x = (i + 0.5) * scale - 240,
        y = (j + 0.5) * scale - 240,
        k = j * n + i
      const r = sqrt(x * x + y * y),
        u = atan2(x, -y) / tau + 1
      im.data[k * 4 + 3] = 255
      if (r > 241) continue
      angle[k] = floor(mod(u, 1) * steps)
      const q = (u * 60 + (0.018 * (r - 190)) / 50) * tau,
        phase = 0.5 + 0.5 * cos(q)
      const facet = phase * phase,
        glint = facet * facet * facet
      const rim = ramp(r, 242, 205)
      const aperture = 180 + 37 * (1 - phase)
      const inner = ramp(r, aperture - 74, aperture + 25)
      const h = inner * rim
      a[k] = h * (0.3 + 0.57 * phase + 0.05 * glint) + 0.13 * disk((r - 210) / 20) * rim
      b[k] = ramp(r, 70, 207) * rim * (0.02 + 0.24 * glint) * disk((r - 175) / 66)
      bloom[k] =
        (0.25 * disk((r - 184) / 48) + 0.09 * disk((r - 206) / 65)) * (0.2 + 0.8 * rim) +
        0.18 * disk((r - 42) / 11)
    }
  cache = { n, tile, ctx, im, angle, a, b, bloom, lut: new Float32Array(steps * 4) }
  return cache
}
function illuminate(n, state) {
  const { tile, ctx, im, angle, a, b, bloom, lut } = glass(n)
  const { sec, left, right, base } = state
  const ignite = ramp(sec, 0.68, 1.12),
    carry = 1 - ramp(sec, 0, 1.32)
  for (let j = 0; j < steps; j++) {
    const v = (j * 60) / steps,
      d = piece(v - left),
      e = piece(v - right)
    const l = (disk(d / 3.12) + 0.46 * disk((d + 4.3) / 7.3)) * ignite
    const r = (disk(e / 3.12) + 0.46 * disk((e - 4.3) / 7.3)) * ignite
    const p = piece(v - base)
    const flash = carry * disk(p / 4)
    const f = clamp(l + r + flash)
    const amp = min(1.5, 0.92 * (l + r) + flash * 1.46)
    const band =
      0.064 +
      0.035 * disk(piece(v - base - 30) / 12) +
      0.083 * (1 - ramp(abs(piece(v - state.center)), state.open - 1.2, state.open + 1.2))
    lut[4 * j] = amp + band
    lut[4 * j + 1] = 0.55 * amp + 0.92 * f * f + 2 * flash
    lut[4 * j + 2] = 0.1 + amp
    lut[4 * j + 3] = (r - l + flash * 0.4) / (l + r + flash + 0.06)
  }
  const data = im.data
  for (let j = 0, k = 0; j < angle.length; j++, k += 4) {
    const i = angle[j] * 4
    const light = a[j] * lut[i] + b[j] * lut[i + 1] + bloom[j] * lut[i + 2]
    const warm = lut[i + 3],
      hi = max(0, light - 0.78),
      v = light * light
    data[k] = 3 + light * (60 + warm * 12) + hi * 124 + v * 10
    data[k + 1] = 5 + light * (78 - warm * 11) + hi * 110 + v * 8
    data[k + 2] = 13 + light * 189 - hi * 81
  }
  ctx.putImageData(im, 0, 0)
  return tile
}
function baton(c, d, short, aod) {
  c.save()
  c.translate(240, 240)
  c.rotate((d * tau) / 60)
  const h = short ? 119 : 205,
    w = short ? 16 : 9.4
  c.lineCap = 'round'
  if (!aod) {
    for (let k = 0; k < 4; k++) line(c, 0, 0, 0, -h, '#02051336', w + 3 + k * 3)
    const color = short
      ? lin(c, 0, -h, 0, 0, '#d6f4ff', '#93cbff', '#6c89ff', '#4059d1')
      : lin(c, 0, -h, 0, 0, '#f6fcff', '#fdfcff', '#dfe6ff')
    line(c, 0, 0, 0, -h, color, w)
    if (!short) line(c, 0, -h + 1, 0, -h + 36, '#273370', 3.6)
  } else {
    line(c, 0, 0, 0, -h, '#000', w + 2)
    line(c, 0, 0, 0, -h, short ? '#83acde' : '#d1ddfa', w)
    line(c, 0, 0, 0, -h, '#000', w - 5)
  }
  c.restore()
}
function hands(c, s, aod) {
  if (!aod) {
    haze(c, 240, 240, 70, '#090f1e90', '#04081430', '#1b277500')
  }
  baton(c, s.minute, false, aod)
  baton(c, s.hour, true, aod)
  disc(c, 240, 240, 12.4, aod ? '#b7c7df' : '#fafcff')
  disc(c, 240, 240, 7.1, '#050814')
}
function label(c, state, date, aod) {
  const h = two(floor(mod(state.time, 86400) / 3600)),
    m = two(state.base)
  const row = h + ':' + m
  if (!aod) haze(c, 240, 112, 100, '#060a10ff', '#0307179a', '#06061e00')
  lettering(c, row, 240, 106, 30, aod ? '#a3b0c9' : '#f7fbff', { scale: 1.06, track: 14 })
  if (!aod)
    lettering(c, names[date.getDay()] + ' ' + two(date.getDate()), 240, 142, 14, '#acccff', {
      track: 95,
      face: 'strong',
    })
}
function counter(c, s) {
  const n = 60 - floor(s.sec)
  const delta = (24 * (60 - s.sec)) / 60
  haze(c, 240, 335, 85, '#111a52cc', '#08123755', '#05143e00')
  disc(c, 240 - delta, 325, 12, lin(c, 230, 312, 230, 338, '#ffffff', '#9cd5ff', '#3648ba'))
  c.save()
  c.globalCompositeOperation = 'lighter'
  disc(c, 240 + delta, 325, 12, lin(c, 240, 312, 240, 339, '#7376d7', '#aca8ea', '#2d307f'))
  c.restore()
  lettering(c, two(n) + 's', 240, 359, 17, '#d8e9ff', { track: 35, face: 'strong' })
}
// Keep both readouts off the hands. Prefer twelve and six. If a hand
// passes a slot, the smaller side slots can take its contents.
const slots = [
  [240, 117, 1],
  [240, 342, 1],
  [122, 240, 0.73],
  [358, 240, 0.73],
]
function free(slot, clock, counter) {
  const [x, y, z] = slots[slot]
  const w = z * (counter ? 42 : 68) + 12,
    h = z * (counter ? 36 : 38) + 12
  for (const hour of [true, false]) {
    const a = ((hour ? clock / 720 : floor(clock / 60)) * tau) / 60
    for (let r = 16; r < (hour ? 127 : 209); r += 3) {
      if (abs(240 + sin(a) * r - x) < w && abs(240 - cos(a) * r - y) < h) return false
    }
  }
  return true
}
function arrange(time) {
  const at = floor(time / 60) * 60 + 30
  const clock = [0, 3, 2, 1].find((i) => free(i, at, false))
  const count = [1, 2, 3, 0].find((i) => i !== clock && free(i, at, true))
  return [clock, count]
}
function readouts(c, s, date, aod) {
  const now = arrange(s.time),
    before = arrange(s.time - 60)
  function put(n, index, alpha) {
    if (alpha <= 0 || index === undefined) return
    const [x, y, scale] = slots[index]
    c.save()
    c.globalAlpha = alpha
    c.translate(x, y)
    c.scale(scale, scale)
    c.translate(-240, n === 0 ? (aod ? -106 : -117) : -342)
    if (n === 0) label(c, s, date, aod)
    else counter(c, s)
    c.restore()
  }
  for (let k = 0; k < (aod ? 1 : 2); k++) {
    if (aod || now[k] === before[k]) put(k, now[k], 1)
    else {
      const t = ramp(s.sec, 0, 0.35)
      put(k, before[k], 1 - t)
      put(k, now[k], t)
    }
  }
}
function beads(c, s) {
  const fade = ramp(s.sec, 0.85, 1.17)
  for (const a of [s.left, s.right]) {
    c.save()
    c.translate(240, 240)
    c.rotate((a * tau) / 60)
    c.globalAlpha = fade
    haze(c, 0, -211, 18, '#ffffffdd', '#c5ddff4a', '#6d87fa00')
    disc(c, 0, -211, 3.4, '#ffffff')
    c.restore()
  }
  if (s.sec < 1.25) {
    c.save()
    c.translate(240, 240)
    c.rotate((s.base * tau) / 60)
    const y = -211 + 422 * ramp(s.sec, 0.04, 1.06)
    c.globalAlpha = 1 - ramp(s.sec, 0.98, 1.24)
    haze(c, 0, y, 47, '#e0fffffa', '#86abff72', '#364aff00')
    disc(c, 0, y, 4, '#fff')
    c.restore()
  }
}
function ambientRing(c) {
  for (let i = 0; i < 60; i++) {
    c.save()
    c.translate(240, 240)
    c.rotate((i * tau) / 60)
    c.lineCap = 'round'
    line(c, 0, -216, 0, i % 5 ? -212 : -200, i % 5 ? '#293456' : '#63739e', i % 5 ? 1.6 : 3)
    c.restore()
  }
}
function draw(c, n, state = {}) {
  const { ambient = false, video = false, date = new Date(2026, 11, 29) } = state
  let time = state.time ?? times.Verge
  if (ambient) time = 60 * floor(time / 60)
  const s = sweep(time)
  s.time = time
  if (ambient) s.minute = s.base
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#111318'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  if (ambient) {
    c.fillStyle = '#000'
    c.fillRect(0, 0, 480, 480)
    ambientRing(c)
  } else c.drawImage(illuminate(n, s), 0, 0, 480, 480)
  if (!ambient) beads(c, s)
  readouts(c, s, date, ambient)
  hands(c, s, ambient)
  c.restore()
}
function story(face, t) {
  const u = min(1, t / 11)
  return { time: 10 * 3600 + 8 * 60 + 2 + t + 45.5 * u * u * (3 - 2 * u), video: true }
}
module.exports = { draw, times, init, story, sweep, arrange }
