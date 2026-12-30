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
  const ky = size / 1434,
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
function mark(c, d, ink, w = 0) {
  const q = (paths[d] ??= new Path2D(d))
  if (w) {
    c.strokeStyle = ink
    c.lineWidth = w
    c.stroke(q)
  } else {
    c.fillStyle = ink
    c.fill(q)
  }
}
function icon(c, name, x, y, size, col, bg, v = 76) {
  c.save()
  c.translate(x, y)
  c.scale(size / 32, size / 32)
  if (name === 'heart') {
    mark(
      c,
      'M0 13.4C-1.65 13.4 -14.8 3.6 -14.8 -4.3C-14.8 -13 -5 -16 0 -9.6C5 -16 14.8 -13 14.8 -4.3C14.8 3.6 1.65 13.4 0 13.4Z',
      col,
    )
  } else if (name === 'steps') {
    c.rotate(0.32)
    mark(
      c,
      'M-12 -3C-13.6 -7 -13.8 -15 -8.2 -15C-3.7 -15 -1.3 -7.4 -2.2 -3.7L-3.2 0L-11.4 0Z M-11.5 2.6L-3 2.6L-3.3 5Q-3.8 8.7 -7.2 8.7Q-11.5 8.7 -11.5 5Z M3.5 7C1 3 1.4 -8 7.4 -8C13.1 -8 13.5 0 12 4L11 7Z M3.5 9.4H11Q11.7 16 7.4 16Q3 16 3.5 9.4Z',
      col,
    )
  } else if (name === 'battery') {
    c.beginPath()
    c.roundRect(-15, -9.3, 27, 18.6, 4.3)
    c.lineWidth = 2.8
    c.strokeStyle = col
    c.stroke()
    line(c, 16, -2.6, 16, 2.6, col, 2.7)
    if (v > 0) {
      c.beginPath()
      c.roundRect(-12, -6.2, (21 * v) / 100, 12.4, 1.5)
      c.fillStyle = col
      c.fill()
    }
  } else if (name === 'sky') {
    c.save()
    c.translate(6, -6)
    disc(c, 0, 0, 6.4, col)
    for (let i = 0; i < 8; i++) {
      line(c, 0, -9.9, 0, -12.3, col, 2.4)
      c.rotate(PI / 4)
    }
    c.restore()
    const d = 'M-10 13C-19 13 -20 1 -11 0C-9 -9 5 -10 7 1C16 0 16 13 8 13Z'
    mark(c, d, bg, 4.6)
    mark(c, d, col)
  } else if (name === 'cal') {
    c.beginPath()
    c.roundRect(-13, -11, 26, 25, 5)
    c.fillStyle = col
    c.fill()
    for (let x of [-6, 6]) {
      line(c, x, -10, x, -14, col, 3.4)
    }
    line(c, -9, -4, 9, -4, bg, 2.5)
    for (let x of [-6, 0, 6]) disc(c, x, 3, 1.8, bg)
  } else if (name === 'therm') {
    c.beginPath()
    c.roundRect(-4, -14, 8, 21, 4)
    c.strokeStyle = col
    c.lineWidth = 3
    c.stroke()
    disc(c, 0, 8, 7, col)
    disc(c, 0, 8, 4, bg)
  } else if (name === 'moon') {
    mark(c, 'M2 -14C-16 -16 -20 10 -3 14C5 16 13 11 14 5C5 9 -6 -1 2 -14Z', col)
    mark(c, 'M9 -14 Q10 -9 15 -8 Q10 -7 9 -2 Q8 -7 3 -8 Q8 -9 9 -14', col)
  } else if (name === 'pin') {
    mark(c, 'M0 15C-4 11 -12 3 -12 -4A12 12 0 1 1 12 -4C12 3 4 11 0 15Z', col)
    disc(c, 0, -4, 4, bg)
  } else if (name === 'check') {
    mark(c, 'M-11 1L-4 8L11 -8', col, 4)
  }
  c.restore()
}
const vec = (a, r) => [r * cos(a), r * sin(a)]
function arc(c, r, a, b, ink, sw) {
  c.beginPath()
  c.arc(0, 0, r, a, b)
  c.strokeStyle = ink
  c.lineWidth = sw
  c.stroke()
}
const d2r = PI / 180
const unit = tau / 60
const wrap = (a) => mod(a + PI, tau) - PI
function blend(col, f) {
  return (
    '#' +
    col
      .slice(1)
      .match(/../g)
      .map((h) =>
        Math.round(parseInt(h, 16) * f)
          .toString(16)
          .padStart(2, '0'),
      )
      .join('')
  )
}
function pill(c, x, y, w, h, r, col, sw = 0) {
  c.beginPath()
  c.roundRect(x - w / 2, y - h / 2, w, h, r)
  if (sw) {
    c.lineWidth = sw
    c.strokeStyle = col
    c.stroke()
  } else {
    c.fillStyle = col
    c.fill()
  }
}
const label = (c, str, x, y, h, col, w = 999, face = 'text', track = 0) =>
  lettering(c, str, x, y, h, col, { face, width: w, track })
// Waymark. Angles go clockwise from the top of the display.
const px = (ang, r) => vec((ang - 90) * d2r, r)
function orbit(c, r, lo, hi, col, width) {
  if (hi > lo) arc(c, r, (lo - 90) * d2r, (hi - 90) * d2r, col, width)
}
function local(c, x, y, ang, fn) {
  c.save()
  c.translate(x, y)
  c.rotate(ang * d2r)
  fn()
  c.restore()
}
function glass(c, x, y, r, color, alpha) {
  const g = c.createRadialGradient(x, y, 0, x, y, r)
  g.addColorStop(0, color + alpha)
  g.addColorStop(1, color + '00')
  c.fillStyle = g
  c.fillRect(-240, -240, 480, 480)
}
function sign(c, key, x, y, s, ink, cut = '#080a10') {
  local(c, x, y, 0, () => {
    c.scale(s / 32, s / 32)
    if (key === 'climb') {
      mark(c, 'M-14 11 H-5 V2 H4 V-7 H13', ink, 4.5)
      mark(c, 'M-14 -6L-5 -15M-13 -15H-5V-7', ink, 3.4)
    } else if (key === 'sunset') {
      arc(c, 10, PI, 2 * PI, ink, 3)
      line(c, -15, 2, 15, 2, ink, 3)
      line(c, -9, 8, 9, 8, ink, 3)
    } else if (key === 'watch') {
      pill(c, 0, 0, 15, 31, 4, ink)
      pill(c, 0, 0, 25, 22, 7, ink)
      pill(c, 0, 0, 18, 15, 4, cut)
    } else if (key === 'phone') {
      pill(c, 0, 0, 19, 29, 4.5, ink, 3.6)
      line(c, -2, 10, 2, 10, ink, 1.7)
    } else if (key === 'sun') {
      disc(c, 0, 0, 8.8, ink)
      for (let i = 0; i < 8; i++) {
        line(c, 0, 12.1, 0, 15, ink, 3.1)
        c.rotate(PI / 4)
      }
    } else if (key === 'fire') {
      mark(
        c,
        'M-1 -16C1 -10 -10 -4 -7 -10C-21 6 -7 18 2 15C14 13 15 0 9 -6C9 -2 7 0 5 0C7 -7 3 -14 -1 -16Z',
        ink,
      )
    } else if (key === 'flag') {
      line(c, -10, -13, -10, 14, ink, 3.5)
      mark(c, 'M-10 -12 C-3 -19 6 -7 13 -13L13 3C3 10 -1 0 -10 5 Z', ink)
    } else if (key === 'walk') {
      disc(c, 3, -12, 3.8, ink)
      mark(c, 'M-2 -5L-9 -1L-10 5 M-6 15L-1 5L1 -6L6 0L11 2 M0 3L6 7L8 15', ink, 3.8)
    } else if (key === 'time') {
      disc(c, 0, 0, 12.9, ink, 3.5)
      mark(c, 'M0 -7 V1 L5 4', ink, 3)
    } else if (key === 'meet') {
      pill(c, 0, 1, 28, 25, 5, ink)
      line(c, -7, -14, -7, -9, ink, 3.6)
      line(c, 7, -14, 7, -9, ink, 3.6)
      line(c, -10, -5, 10, -5, cut, 2.7)
      mark(c, 'M-5 3 L-1 7 L6 0', cut, 2.6)
    } else icon(c, key, 0, 0, 32, ink, cut)
  })
}
const themes = [
  ['#75f0da', '#8cc7ff', '#eff7fb', '#ffcb99', '#143134'],
  ['#ffce83', '#75e4cf', '#fff8ea', '#ffc091', '#2e2a20'],
  ['#ffa990', '#bea7ff', '#fff1ee', '#ffdc99', '#361f22'],
  ['#cfbaff', '#83ceff', '#f9f5ff', '#ffb5ba', '#27233e'],
  ['#f0f3f5', '#b2bcc8', '#f4f7ff', '#dde3ed', '#262a30'],
  ['#bce989', '#7fd6ca', '#f3ffe8', '#ffd5a5', '#1d3022'],
]
const defaults = {
  time: 36540,
  date: null,
  theme: 0,
  watch: 82,
  phone: 63,
  steps: 7390,
  kcal: 1940,
  heart: 72,
  temp: 23,
  event: 640,
  place: 'Riverside',
  walk: 16,
  km: 1.2,
  bearing: 38,
  gradient: true,
  format24: true,
  leading: true,
  ambient: false,
  variant: 1,
  aod: 0,
  pulse: true,
  daily: false,
  distance: 5.6,
  active: 37,
  floors: 8,
  sunset: 1124,
}
const times = { Waymark: 36540 }
const hhmm = (t, o) => {
  const m = mod(floor(t), 1440)
  const h = o.format24 ? floor(m / 60) : floor(m / 60) % 12 || 12
  return (o.leading ? two(h) : h) + ':' + two(m % 60)
}
function model(state = {}) {
  const o = { ...defaults, ...state }
  const [a, b, w, d, bg] = themes[o.theme]
  const t = floor(o.time / 60)
  const left = o.event - t
  const spare = left - o.walk
  const date = o.date ? new Date(o.date) : new Date(2026, 8, 9 + floor(t / 1440))
  const chars = Array.from(o.place.normalize('NFD'))
    .filter((g) => letters.text[g])
    .join('')
    .trim()
  const place = chars.length > 12 ? chars.slice(0, 10) + '..' : chars || 'Event'
  const daily = o.daily || o.event == null || left < 0
  return {
    ...o,
    daily,
    a,
    b,
    w,
    d,
    bg,
    t,
    left,
    spare,
    depart: hhmm(o.event - o.walk, o),
    date,
    place,
    clock: hhmm(t, o),
    day: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][date.getDay()] + ' ' + date.getDate(),
    alert: spare < 0 ? '#ff9981' : spare === 0 ? '#ffdb78' : a,
  }
}
function pair(c, key, value, x, y, col, w, h = 21, span = 66, iconSize = 25) {
  const box = (Array.from(value, (ch) => letters.text[ch][2]).reduce((a, b) => a + b, 0) * h) / 1434
  const width = min(span, box)
  sign(c, key, x - (width + 6) / 2, y, iconSize, col)
  label(c, value, x + (iconSize + 6) / 2, y, h, w, span, 'text', -24)
}
function upper(c, o) {
  const { a, b, w, d, ambient, steps, kcal, heart } = o
  // Top line pairs each activity reading with its own shoulder.
  if (!ambient) {
    for (let i = 0; i < 2; i++) {
      const p = clamp(i ? kcal / 2400 : steps / 10000),
        ink = i ? a : b
      for (let j = 0; j < 15; j++) {
        const ang = (i ? 1 : -1) * (39 + j * 3.3)
        const r = 219
        const on = j < Math.round(15 * p)
        line(c, ...px(ang, r - 6), ...px(ang, r + 6), on ? ink : blend(ink, 0.25), j % 5 === 0 ? 6.7 : 4.2)
      }
    }
  }
  pair(c, 'steps', String(steps), -61, -186, b, w, 19.6, 68, 24)
  pair(c, 'fire', String(kcal), 63, -186, a, w, 19.6, 60, 24)
  for (let j = 0; j < 3; j++) {
    const x = (j - 1) * 110,
      v = [o.watch, heart, o.phone][j],
      ink = [b, d, a][j]
    const phase = mod((o.time * heart) / 60, 1)
    const beat = o.pulse && !ambient ? ramp(phase, 0, 0.08) * (1 - ramp(phase, 0.08, 0.36)) : 0
    pair(
      c,
      ['watch', 'heart', 'phone'][j],
      String(v),
      x,
      -126,
      ink,
      w,
      24,
      54,
      26 + (j === 1 ? beat * 3 : 0),
    )
    if (ambient) continue
    if (j !== 1) {
      const frac = clamp(v / 100)
      line(c, x - 40, -94, x + 40, -94, blend(ink, 0.25), 8)
      if (v) line(c, x - 40, -94, x - 40 + 80 * frac, -94, ink, 8)
    } else {
      local(c, 0, -94, 0, () => {
        mark(c, 'M-40 0 H-23 Q-20 0 -18 -3 T-13 0 H-7 L-2 -10 L4 9 L10 -2 Q13 -6 17 -2 L21 0 H40', ink, 3.4)
      })
    }
  }
}
function bearing(c, o) {
  const { a, b, d, bg, km, ambient } = o
  local(c, -141, -4, 0, () => {
    const outline =
      'M-14 -62Q0 -68 14 -62L48 -45 Q62 -38 62 -21 V21Q62 38 48 45L14 62Q0 68 -14 62L-48 45Q-62 38 -62 21V-21Q-62 -38 -48 -45Z'
    mark(c, outline, ambient ? blend(a, 0.47) : bg, ambient ? 2.8 : 0)
    if (!ambient)
      for (let i = 0; i < 13; i++) {
        const ang = -108 + i * 18
        line(
          c,
          ...px(ang, 49),
          ...px(ang, i % 3 ? 47 : 43),
          blend(b, i % 3 ? 0.49 : 0.85),
          i % 3 ? 2.4 : 3.5,
        )
      }
    if (o.daily || ambient) sign(c, o.daily ? 'walk' : 'pin', 0, -10, 38, a)
    else
      local(c, 0, -9, o.bearing, () => {
        c.scale(0.86, 0.86)
        mark(c, 'M-2 -28Q0 -33 2 -28L23 18Q24 23 19 21L0 13L-19 21Q-24 23 -23 18Z', a)
        mark(c, 'M0 -30L0 13L19 21Q24 23 23 18L2 -28Q1 -30 0 -30Z', blend(a, 0.66))
      })
    label(c, (o.daily ? o.distance : km).toFixed(1) + ' km', 0, 30, 17.5, o.w, 86, 'text', -20)
  })
}
function clock(c, o) {
  label(c, o.clock, 64, -21, 75, o.a, 273, 'strong', -75)
  label(c, o.day, -2, 43, 22, o.w, 98, 'text', -20)
  pair(
    c,
    o.t % 1440 >= 1080 || o.t % 1440 < 360 ? 'moon' : 'sun',
    String(o.temp).replace('-', '−') + '°C',
    125,
    43,
    o.d,
    o.w,
    22,
    72,
    29,
  )
}
function lower(c, o) {
  const { a, b, w, d, alert, daily, spare, ambient } = o
  const col = daily ? a : alert
  const leave = spare === 0 ? 'GO NOW' : spare < 0 ? 'ETA ' + hhmm(o.t + o.walk, o) : 'LEAVE ' + o.depart
  const left = daily ? String(o.active) + 'm' : o.walk + 'm'
  const right = daily ? String(o.floors) : (spare > 0 ? '+' : spare < 0 ? '−' : '') + abs(spare) + 'm'
  const band = daily ? (o.active >= 60 ? 'GOAL MET' : 60 - o.active + 'm TO GO') : leave
  pair(c, 'walk', left, -136, 104, b, w, 22, 58, 27)
  pair(c, daily ? 'climb' : 'time', right, 136, 104, col, col, 22, 64, 25)
  const width = 153
  pill(c, 0, 107, width, 48, 24, ambient ? col : blend(col, 0.24), ambient ? 2 : 0)
  label(c, band, 0, 107, 18, col, width - 20, 'text', -18)
  const frac = clamp(daily ? o.active / 60 : o.walk / max(1, o.left))
  const ry = 150

  const style = o.variant
  const extent = style === 1 ? 146 : 132
  const point = (p) => [(2 * p - 1) * extent, ry + (style === 1 ? 13 - 28 * (2 * p - 1) ** 2 : 0)]
  const path = (from, to, ink, weight) => {
    if (to <= from) return
    c.beginPath()
    for (let j = 0; j <= 80; j++) c.lineTo(...point(from + ((to - from) * j) / 80))
    c.strokeStyle = ink
    c.lineWidth = weight
    c.stroke()
  }
  const ink = daily ? col : b
  const size = ambient ? 2.5 : 7
  path(0, 1, blend(w, 0.19), size)
  path(0, frac, ink, size)
  if (style === 2) path(frac, 1, col, size)
  else
    for (let i = 0; i <= 22; i++) {
      const p = i / 22
      if (p <= frac + 0.036) continue
      const [x, y] = point(p)
      const angle = style === 1 ? -Math.atan(((2 * p - 1) * 56) / extent) / d2r : 0
      local(c, x, y, angle, () => {
        if (style === 1) line(c, 0, -4.5, 0, 4.5, col, ambient ? 2 : 4)
        else mark(c, 'M-2 -4 L2 0 L-2 4', col, ambient ? 1.8 : 3.1)
      })
    }
  disc(c, ...point(frac), 10.4, '#020505')
  disc(c, ...point(frac), 6.4, w)
  if (daily) pair(c, 'sunset', 'Sunset ' + hhmm(o.sunset, o), 0, 195, b, w, 19, 146, 25)
  else {
    const width = min(
      119,
      (Array.from(o.place, (g) => letters.text[g][2]).reduce((u, v) => u + v, 0) * 19) / 1434,
    )
    const half = (width + 126) / 2
    pair(c, 'meet', hhmm(o.event, o), -half + 49, 195, b, w, 20, 70, 24)
    disc(c, 110 - half, 195, 2.35, blend(w, 0.68))
    label(c, o.place, half - width / 2, 195, 19.5, w, width, 'text', -24)
  }
}
function draw(c, n, state = {}) {
  const o = model(state)
  const { a, b, w, d, bg, ambient, gradient } = o
  c.save()
  c.clearRect(0, 0, n, n)
  if (o.video) {
    c.fillStyle = '#191d22'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  c.lineCap = 'round'
  c.lineJoin = 'round'
  disc(c, 0, 0, 240, '#000')
  c.clip()
  if (gradient && !ambient) {
    glass(c, -90, -158, 310, b, '28')
    glass(c, 98, 182, 286, a, '1d')
  }
  if (ambient) {
    o.a = blend(a, 0.83)
    o.w = blend(w, 0.76)
    o.b = blend(b, 0.78)
  }
  if (ambient && o.aod === 2) label(c, o.clock, 0, 0, 78, o.a, 316, 'strong', -76)
  else {
    if (!ambient || o.aod === 0) upper(c, o)
    else {
      pair(c, 'watch', o.watch + '%', -66, -125, o.b, o.w, 21, 64, 24)
      pair(c, 'phone', o.phone + '%', 66, -125, o.a, o.w, 21, 64, 24)
    }
    bearing(c, o)
    clock(c, o)
    lower(c, o)
  }
  c.restore()
}
const profiles = [
  {},
  { theme: 1, variant: 3, time: 36570, place: 'Park gate', km: 0.8, walk: 10, event: 625, bearing: -42 },
  { theme: 2, variant: 2, time: 57840, place: 'Studio', event: 989, walk: 12, km: 0.9, bearing: 70 },
  { theme: 3, time: 67140, place: 'Gallery', km: 1.6, walk: 20, event: 1150, bearing: 305 },
  { theme: 4, variant: 3, time: 40800, place: 'Museum', km: 0.5, walk: 7, event: 715, bearing: 15 },
  { theme: 5, variant: 1, time: 53040, place: 'Station', km: 1.7, walk: 19, event: 900, bearing: -14 },
]
function story(face, t) {
  const part = t < 5 ? 0 : t < 10 ? 1 : 2,
    z = t - part * 5
  const turn = ramp(z, 0.8, 3.75)
  if (part === 0)
    return {
      video: true,
      time: 36598 + z,
      bearing: 38 - 66 * turn + 2 * sin(3 * z),
      steps: 7390 + floor(z * 1.72),
    }
  if (part === 1)
    return {
      ...profiles[1],
      video: true,
      time: 36898 + z,
      bearing: -42 + 61 * turn + 2 * sin(z * 3),
      steps: 7800 + floor(z * 1.72),
    }
  if (z < 2.8) return { video: true, time: 37498 + z, event: 640, walk: 16, bearing: 24 + 41 * turn }
  return { video: true, time: 37498 + z, event: 640, walk: 16, ambient: true }
}
async function init() {}
module.exports = { draw, model, defaults, themes, times, profiles, init, story }
// Production exports preserve the approved R2 icon geometry.
module.exports.sign = sign
module.exports.mark = mark
