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
// Hour, minute and second all resolve on the positive X axis.
const times = { Axial: 12 * 3600 + 45 * 60 }
const themes = [
  ['#b4c5ff', '#c0caff', '#a3e5fc'],
  ['#f4f4f6', '#c1c4c9', '#e9e9ef'],
  ['#a2f4d6', '#b6d5d0', '#ffcb99'],
  ['#ffd293', '#ffc6a2', '#fff1c6'],
  ['#e8beff', '#c5b0ee', '#ffb3d2'],
  ['#ffabc0', '#f2b1bd', '#ffd1ab'],
]
const swatches = [
  '#ffffff',
  '#b8bdc6',
  '#ff6575',
  '#ff775a',
  '#fd9144',
  '#ff987f',
  '#ffbd69',
  '#ffd760',
  '#ffac63',
  '#ffd293',
  '#ffed9d',
  '#e1fb92',
  '#ffd878',
  '#a2f4d6',
  '#80efba',
  '#a5de83',
  '#73c887',
  '#51c998',
  '#c3fc68',
  '#8bccfd',
  '#58e1d2',
  '#65babd',
  '#73affb',
  '#9bdbea',
  '#6fa0ea',
  '#83fbfc',
  '#b4c5ff',
  '#c2f1e5',
  '#b5dcff',
  '#a3e5fc',
  '#ad99ff',
  '#bca4ef',
  '#cd93ed',
  '#c5b0ee',
  '#e8beff',
  '#e0b4fc',
  '#ffb3f9',
  '#ff79b8',
  '#ffabc0',
  '#ff93db',
]
const slots = ['steps', 'heart', 'battery', 'sky', 'date']
const profiles = [
  { theme: 0, gate: 'fill' },
  { theme: 1, gate: 'line', format24: false },
  { theme: 2, mode: 1, fields: slots, gate: 'fill' },
  { theme: 3, mode: 2, index: 0, fields: ['none', 'none', 'none', 'none', 'date'], gate: 'edge' },
  { theme: 4, mode: 1, fields: ['none', 'none', 'none', 'none', 'none'], index: 1, gate: 'edge' },
  { theme: 5, mode: 0, gate: 'line', fields: slots },
]
const defaults = {
  theme: 0,
  gate: 'fill',
  mode: 0,
  index: 0,
  aod: 0,
  pill: true,
  showFields: true,
  bars: true,
  format24: true,
  leading: true,
  smooth: true,
  pass: true,
  fields: Array(5).fill('none'),
}
const weekdays = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
const mix = (a, b, t) => a + (b - a) * t
const steps = 6814
function reading(key, date) {
  switch (key) {
    case 'date':
      return [weekdays[date.getDay()], two(date.getDate()), null]
    case 'battery':
      return ['battery', '76%', 0.76]
    case 'heart':
      return ['heart', '72', null]
    case 'steps':
      return ['steps', String(steps), steps / 10000]
    case 'sky':
      return ['sky', '21°', null]
    case 'zone':
      return ['UTC', '+5', null]
    case 'alarm':
      return ['cal', '07:30', null]
    case 'goal':
      return ['check', '8h', 2 / 3]
    default:
      return null
  }
}
function model(state) {
  const o = { ...defaults, ...state },
    t = mod(o.time ?? times.Axial, 86400)
  const { ambient, mode, fields, aod } = o
  const sec = t % 60,
    m = floor(t / 60) % 60,
    h = floor(t / 3600)
  const hour = o.format24 ? h : h % 12 || 12
  const extra = fields.slice(0, 4).some((v) => v !== 'none'),
    left = fields[4] !== 'none'
  const small = mode === 1,
    rich = small || extra
  const config = {
    ...o,
    t,
    m,
    sec,
    h,
    hour: o.leading ? two(hour) : String(hour),
    outerPhase: ambient ? 0 : o.smooth ? sec : floor(sec),
    innerPhase: m + (!ambient && o.smooth ? ramp(sec, 59.64, 60) : 0),
    left,
    extra,
    rich,
    small,
    showData: !ambient || o.showFields,
    minuteR: rich ? 108 : 120,
    minuteTick: rich ? 142 : 159,
    secondsR: small ? 213 : extra ? 198 : 194,
    fieldR: small ? 174 : 162,
    innerLabels: !ambient || aod < 2,
    outerLabels: !ambient && mode !== 2,
    ticks: ambient ? aod === 1 || aod === 2 : o.index !== 2,
  }
  return config
}
function rotor(c, o, outer, accent) {
  const { small, rich, left, outerPhase, innerPhase, innerLabels, outerLabels } = o
  const val = outer ? outerPhase : innerPhase,
    r = outer ? o.secondsR : o.minuteR,
    edge = outer ? 229 : o.minuteTick,
    dataLeft = left && o.showData
  const showNumbers = outer ? outerLabels : innerLabels
  const inline = outer && small && outerLabels && o.index !== 1
  const plain = o.mode === 2 && outer && !o.ambient
  const showMarks = o.ticks || plain
  const ink = outer ? accent : '#c4c8d3'
  for (let j = 0; j < 60; j++) {
    const ang = wrap((val - j) * unit),
      major = j % 5 === 0
    const x = abs(ang),
      away = PI - x
    const aperture = !outer || !o.ambient || !o.pill
    const fadeTicks = aperture ? ramp(x * edge, 43, 55) : 1
    const dimLeft = !outer && dataLeft ? ramp(away * edge, 42, 54) : 1
    const full = o.index === 0 || ((plain || o.ambient) && o.index === 2)
    if (showMarks && (major || full)) {
      shade(c, fadeTicks * dimLeft, () => {
        if (outer && small && outerLabels && o.index === 1) {
          disc(c, ...vec(ang, 229), 2, ink)
        } else if (inline) {
          if (!major) disc(c, ...vec(ang, r), 2.25, blend(ink, 0.78))
        } else if (j === 0 && o.pass && !o.ambient) {
          c.save()
          c.translate(...vec(ang, edge - 6))
          c.rotate(ang)
          mark(c, 'M-8 0 Q-8 -2 -3 -5L4 -8Q9 -9 9 -4V4Q9 9 4 8L-3 5Q-8 2 -8 0Z', accent)
          disc(c, 3, 0, 2.6, '#000')
          c.restore()
        } else {
          let len = major ? 12 : 6
          if (outer && o.extra) len -= major ? 2 : 1
          line(
            c,
            ...vec(ang, edge),
            ...vec(ang, edge - len),
            blend(accent, major ? 0.81 : 0.46),
            major ? 3.9 : 2.7,
          )
        }
      })
    }
    if (showNumbers && major) {
      const w = outer ? (small ? 28 : o.extra ? 30 : 32) : rich ? 30 : 33
      const ht = outer ? (small ? 16 : o.extra ? 17.5 : 19) : rich ? 18 : 19.5
      const strength =
        ramp(x * r, outer ? 52 : 51, outer ? 67 : 63) * (!outer && dataLeft ? ramp(away * r, 45, 56) : 1)
      shade(c, strength, () =>
        label(
          c,
          two(j),
          ...vec(ang, r),
          ht,
          j === 0 && o.pass ? accent : blend(ink, outer ? 0.9 : 0.93),
          w,
        ),
      )
    }
  }
}
// A field has its own radial lane. Numeric progress uses only the
// uninterrupted portion of its arc, so a label never covers the endpoint.
function field(c, i, data, o, col) {
  const r = o.fieldR,
    upper = i < 2,
    right = i % 2 === 1
  const a = [-135, -45, 135, 45][i] * d2r
  const sign = upper === right ? 1 : -1,
    start = a + sign * 0.484
  if (!data) {
    if (o.bars && o.extra) arc(c, r, a - 0.5, a + 0.5, blend(col, 0.29), 4.5)
    return
  }
  const [glyph, v, value] = data
  const mid = a - sign * 0.27,
    L = 0.51
  const x = mid + sign * L
  if (value !== null || o.bars) {
    const lo = min(x, start),
      hi = max(x, start)
    arc(c, r, lo, hi, blend(col, 0.28), 5.7)
    if (value !== null) {
      const end = mix(lo, hi, value)
      arc(c, r, lo, end, col, 5.7)
      disc(c, ...vec(end, r), 5.5, col)
    }
  }
  const at = value === null && !o.bars ? a : mid
  const top = upper ? 1 : -1
  function glyphAt(offset, fn) {
    c.save()
    const θ = at + (top * offset) / r
    c.translate(...vec(θ, r))
    c.rotate(θ + (top * PI) / 2)
    fn()
    c.restore()
  }
  const isText = glyph === glyph.toUpperCase()
  const leftSize = isText ? 32 : 21
  const width = min(70 - leftSize, v.length * 11 + 2)
  const total = leftSize + 5 + width
  glyphAt(-(total - leftSize) / 2, () =>
    isText ? label(c, glyph, 0, 0, 12.5, col, 32) : icon(c, glyph, 0, 0, 19.5, col, '#000'),
  )
  glyphAt((total - width) / 2, () => label(c, v, 0, 0, 16.5, col, width))
}
function leftField(c, data, o, col) {
  const [symbol, value] = data,
    x = o.rich ? -112 : -121
  if (symbol === symbol.toUpperCase()) label(c, symbol, x, -15, 15, col, 56)
  else icon(c, symbol, x, -16, 21, col, '#000')
  label(c, value, x, 12, 23, col, 68, /[^0-9:]/.test(value) ? 'text' : 'strong')
}
function windowShape(c, o, accent, seconds) {
  const { m, sec, gate, ambient, pass, pill: short } = o
  const simple = ambient && short
  const dark = '#080b10',
    mtext = two(m),
    stext = two(floor(sec))
  const solid = gate === 'fill' && !ambient
  const text = solid ? dark : gate === 'line' ? '#f7f8ff' : accent
  const right = gate === 'line' ? 117 : 116
  if (solid) {
    pill(c, 150, 0, 158, 74, [37, 24, 24, 37], blend(seconds, 0.205))
    pill(c, 116, 0, 90, 74, [37, 16, 16, 37], accent)
  } else if (simple) {
    pill(c, 116, 0, 89, 66, 33, accent, 3.2)
  } else if (gate === 'edge') {
    mark(
      c,
      'M231 -25H184C160 -25 163 -37 136 -37H108A37 37 0 1 0 108 37H136C163 37 160 25 184 25H231',
      accent,
      3.2,
    )
  } else {
    mark(c, 'M232 -34H106 A34 34 0 0 0 106 34H232', accent, 3.1)
  }
  label(c, mtext, right, 0, solid ? 37 : 38, text, 67, solid ? 'strong' : 'main', -26)
  if (!ambient && o.mode !== 2) {
    label(c, stext, 196, 0, gate === 'edge' ? 22 : 24, seconds, 45, 'text')
    if (gate === 'line') disc(c, 162, 0, 3.2, accent)
  } else if (!simple) {
    line(c, 174, 0, 215, 0, blend(accent, 0.67), 3.3)
  }
}
function draw(c, n, state = {}) {
  const o = model(state)
  const { hour, rich, video, ambient, showData, fields, t } = o
  const colors = o.colors ?? themes[o.theme],
    [a, s, k] = colors
  const date = o.date ?? new Date(2026, 11, 30)
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#1a1a1f'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  c.lineCap = 'round'
  c.lineJoin = 'round'
  disc(c, 0, 0, 240, '#000')
  c.clip()
  rotor(c, o, true, s)
  rotor(c, o, false, a)
  if (showData) {
    if (o.extra) for (let j = 0; j < 4; j++) field(c, j, reading(fields[j], date), o, k)
    if (o.left) leftField(c, reading(fields[4], date), o, k)
  }
  label(c, hour, 0, 0, rich ? 76 : 80, ambient ? '#d8dbe3' : '#f6f7ff', rich ? 111 : 117, 'main', -64)
  windowShape(c, o, a, s)
  if (!ambient && o.pass) carry(c, o, a, s)
  c.restore()
}
// The zero index continues along the window rim. It lands at the join
// when seconds wrap. Every sixtieth pass travels one window further.
function carry(c, o, accent, seconds) {
  const offset = mod(o.t + 30, 60) - 30
  if (offset < -1.35 || offset > 0.52) return
  const toHour = mod(Math.round(o.t - offset), 3600) === 0
  const q = ramp(offset, -1.35, 0)
  const u = ramp(offset, 0, 0.52)
  const strength = ramp(offset, -1.35, -1.04) * (1 - u)
  const tip = toHour ? 77 : 159
  const x = mix(225, tip, q)
  const upper = o.gate === 'edge' ? -25 : o.gate === 'line' ? -34 : -37
  let y = upper
  if (o.gate === 'edge') y = -25 - 12 * ramp(x, 184, 136)
  if (o.gate === 'fill')
    y = -37 + 12 * ramp(x, 210, 225) + 6 * ramp(x, 145, 160) * (1 - ramp(x, 160, 176))
  if (toHour) y += (abs(y) - 13) * ramp(x, 106, 77)
  const tone = q < 0.53 ? seconds : accent
  shade(c, strength, () => {
    disc(c, x, y, 7.4, '#000')
    disc(c, x, y, 4.7 + 1.55 * sin(PI * q), tone)
    if (offset > 0) disc(c, x, y, 6 + 7 * u, tone, 2.1 * (1 - u))
  })
}
function story(face, time) {
  const phase = mod(time, 15)
  const slot = phase < 5 ? 0 : phase < 9 ? 1 : 2
  const origin = [0, 5, 9][slot]
  const base = [12 * 3600 + 44 * 60 + 56.7, 10 * 3600 + 47 * 60 + 33, 23 * 3600 + 59 * 60 + 56.3][slot]
  const look = [profiles[0], profiles[2], { ...profiles[1], format24: true, leading: true }][slot]
  const t = base + phase - origin
  return { ...look, video: true, time: t, date: new Date(2026, 11, t >= 86400 ? 31 : 30) }
}
async function init() {}
module.exports = { draw, model, themes, profiles, slots, swatches, defaults, init, times, story }
