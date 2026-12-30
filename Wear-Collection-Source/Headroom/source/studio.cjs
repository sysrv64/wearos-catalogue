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
const palettes = [
  ['#8c3b19', '#ffb596', '#3d251c', '#291b15', '#ffede5', '#ffede5', '#4e1d07', '#ffb596', '#ffb4ab', '#3a1606'],
  ['#bdd0ff', '#d7b9ff', '#273353', '#1c2231', '#edf1ff', '#101e40', '#301449'],
  ['#a9e9d0', '#ffe39b', '#183e37', '#172928', '#ecfff6', '#0a3128', '#402906'],
  ['#ffd2c1', '#ffb4c8', '#512e32', '#302126', '#fff0e8', '#431d15', '#44152b'],
  ['#3b5389', '#d8befe', '#293247', '#232b3c', '#eef2ff', '#eff4ff', '#35144c', '#b9cfff'],
  ['#d0f0a7', '#ffbf96', '#32412d', '#1e2a20', '#f4fce6', '#152e14', '#4b210d'],
  ['#e5e7ed', '#bec6d8', '#363940', '#202226', '#fcfcfc', '#101316', '#121623'],
]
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
// Offset the intersection of two convex regions then round its boundary.

const panels = {}
function paint(c, path, q, col, edge) {
  c.lineJoin = 'round'
  c.lineWidth = q * 2
  c.fillStyle = col
  c.strokeStyle = col
  if (q) c.stroke(path)
  c.fill(path)
  if (edge) {
    c.strokeStyle = c.fillStyle = '#000'
    c.lineWidth = q * 2 - 4.8
    if (q) c.stroke(path)
    c.fill(path)
  }
}
function tile(c, l, t, r, b, q, col, edge = false, rad = 227, cache = true) {
  const id = [l, t, r, b, q, rad].join('_')
  let panel = panels[id]
  if (!panel) {
    const path = new Path2D()
    let used = false
    for (let side of [1, -1])
      for (let j = 0; j <= 400; j++) {
        const top = max(t + q, 240 - rad + q),
          bottom = min(b - q, 240 + rad - q)
        let y = top + ((bottom - top) * (side > 0 ? j : 400 - j)) / 400
        let w = sqrt(max(0, (rad - q) ** 2 - (y - 240) ** 2))
        let x = max(l + q, 240 - w),
          last = min(r - q, 240 + w)
        if (x <= last) {
          if (!used) path.moveTo(x, y)
          else path.lineTo(side > 0 ? x : last, y)
          used = true
        }
      }
    path.closePath()
    panel = path
    if (cache) panels[id] = path
  }
  paint(c, panel, q, col, edge)
}
// Fixed digit cells keep the minute changes from moving the hour pair.
function digital(c, s, x, y, h, col, ww) {
  const f = letters.main,
    w = ww / 348
  for (let j of [0, 1, 3, 4]) {
    const key = s[j],
      [d, [l, b, r, t]] = f[key],
      center = x + [-134, -54, 0, 54, 134][j] * w
    const k = min(h / 1434, (74 * w) / (r - l))
    c.save()
    c.translate(center + (key === '1' ? (j === 0 || j === 3 ? 9 : -6) : 0), y)
    c.scale(k, -h / 1434)
    c.translate(-(r + l) / 2, -(t + b) / 2)
    c.fillStyle = col
    c.fill((paths[d] ??= new Path2D(d)))
    c.restore()
  }
  for (let i of [-1, 1]) disc(c, x, y + h * 0.188 * i, h * 0.081, col)
}
const times = { Headroom: 608 * 60 }
const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const samples = [
  { battery: 82, steps: 6834, heart: 74, temp: 23 },
  { battery: 100, steps: 24873, heart: 152, temp: -18 },
  { battery: 9, steps: 327, heart: 68, temp: 5 },
  { battery: 54, steps: 10628, heart: 82, temp: 16 },
  { battery: 67, steps: null, heart: null, temp: null },
]
// The mock agenda is defined in local minutes on the displayed date.
// 1445 is 00:05 tomorrow. The preview never reads the user's calendar.
const plan = [
  [510, 535, 'Breakfast', 'Cafe'],
  [630, 655, 'Design review', 'Studio 2'],
  [720, 765, 'Lunch', 'Courtyard'],
  [865, 910, 'Team meeting', 'Room 4'],
  [1030, 1050, 'Check-in', 'Online'],
  [1140, 1170, 'Evening walk', 'Riverside'],
]
const timeText = (m) => two(floor(mod(m, 1440) / 60)) + ':' + two(floor(mod(m, 60)))
function agenda(minute, events) {
  const ev = events.find((e) => e[1] > minute)
  if (!ev) return null
  const [start, end, name, place] = ev,
    active = minute >= start
  const target = active ? end : start
  return { active, target, name, place, start, end, remain: target - minute }
}
function details(state = {}) {
  const {
    time = times.Headroom,
    date = new Date(2026, 11, 30),
    sample = 0,
    metrics = samples[sample],
  } = state
  const minute = floor(time / 60)
  const events =
    state.events ??
    (sample === 1 ? [[1445, 1480, 'Airport shuttle', 'Terminal 1']] : sample === 4 ? [] : plan)
  return {
    minute,
    metrics,
    stamp: days[date.getDay()] + ' ' + date.getDate(),
    item: agenda(minute, events),
    second: mod(floor(time), 60),
  }
}
const label = (c, s, x, y, h, col, w = 500) =>
  lettering(c, String(s), x, y, h, col, { width: w, track: -25 })
function smallArc(c, frac, ink, track) {
  const angle = (t) => PI / 2 + 0.41 - 0.82 * t
  for (let i = 0; i < 4; i++) {
    function piece(col, value) {
      let t = min(value, (i + 1) / 4 - 0.029)
      if (t <= i / 4 + 0.029) return
      c.beginPath()
      c.arc(240, 240, 208, angle(t), angle(i / 4 + 0.029))
      c.strokeStyle = col
      c.lineWidth = 6.7
      c.stroke()
    }
    piece(track, 1)
    piece(ink, frac)
  }
  disc(c, 240 + 208 * cos(angle(frac)), 240 + 208 * sin(angle(frac)), 6.1, ink)
}
function countdown(item, second = 0, ambient = false) {
  if (!item) return null
  const { remain } = item
  const seconds = remain * 60 - (ambient ? 0 : second)
  const last = remain === 1 && !ambient
  const suffix =
    last && seconds < 60
      ? seconds + 's'
      : remain <= 60
        ? remain + 'm'
        : floor(remain / 60) + 'h' + (remain % 60 ? String(remain % 60) + 'm' : '')
  return { seconds, suffix, last }
}
function agendaCap(c, item, p, aod, sec) {
  const [a, b, d, f, txt, ink, purple] = p
  const light = p[7] || a
  const fg = aod ? light : txt
  tile(c, 0, 371, 480, 480, 20, aod ? '#484959' : d, aod)
  if (!item) {
    icon(c, 'check', 157, 409, 29, b)
    label(c, 'Day clear', 263, 406, 25, fg, 150)
    return
  }
  const { remain, active, target } = item
  const { suffix, seconds } = countdown(item, sec, aod)
  const hasArc = remain <= 60,
    accent = active ? light : b
  const stamp = timeText(target)
  let y = hasArc ? 402 : 407
  const width = hasArc ? 90 : 107
  const x = hasArc ? 307 : 299
  if (active) {
    label(c, 'Ends', hasArc ? 146 : 139, y, 19, accent, hasArc ? 51 : 44)
    label(c, stamp, hasArc ? 217 : 203, y, 23, fg, hasArc ? 70 : 65)
  } else {
    icon(c, 'cal', hasArc ? 141 : 139, y + 1, 27, accent, aod ? '#000' : d)
    label(c, stamp, hasArc ? 206 : 199, y, 25, fg, hasArc ? 88 : 82)
  }
  if (!aod) {
    c.fillStyle = accent
    c.beginPath()
    c.roundRect(x - width / 2, y - 20, width, 41, 21)
    c.fill()
  }
  label(
    c,
    suffix,
    x,
    y,
    hasArc ? 23 : 21,
    aod ? accent : active ? (p[9] || (p[7] ? '#122649' : ink)) : purple,
    width - 19,
  )
  if (hasArc) smallArc(c, seconds / 3600, accent, aod ? '#393846' : '#ffffff42')
}
function reading(c, v, x, y, h, col, w) {
  if (v == null) line(c, x - 12, y, x + 12, y, col, 4)
  else label(c, v, x, y, h, col, w)
}
function head(c, model, p, aod) {
  const [a, b, d, f, txt, ink] = p,
    light = p[7] || a
  const { stamp, metrics, minute } = model
  const level = metrics.battery,
    fg = aod ? light : ink
  if (!aod) tile(c, 0, 0, 480, 252, 37, a)
  const y = 76
  const low = level != null && level <= 10
  const limit = level === 100 ? 71 : level < 10 ? 42 : 55
  const fw = (str) => Array.from(str, (ch) => letters.text[ch][2] - 25).reduce((u, v) => u + v, 25) / 1434
  const dateW = min(108, fw(stamp) * 25)
  const batteryW = level == null ? 28 : min(limit, fw(level + '%') * 22.5)
  const split = 240 + (dateW - (batteryW + 38)) / 2
  label(c, stamp, split - 18 - dateW / 2, y, 25.2, fg, dateW)
  disc(c, split, y + 1, 3.3, fg)
  const tint = low ? (aod || p[7] ? '#ffb79d' : '#902d23') : fg
  icon(c, 'battery', split + 31, y + 1, 27.5, tint, a, level ?? 0)
  reading(c, level == null ? null : level + '%', split + 55 + batteryW / 2, y + 1, 22.5, tint, batteryW)
  digital(c, timeText(minute), 240, 179, 99, fg, 352)
}
function metricsRow(c, model, p, aod) {
  const [a, b, d, f, txt, ink, purple] = p
  const { steps, heart, temp } = model.metrics
  const light = p[7] || a
  const bg = aod ? '#000' : f,
    fg = aod ? light : txt,
    edge = '#484959'
  tile(c, 0, 260, 178, 363, 26, aod ? edge : f, aod)
  tile(c, 302, 260, 480, 363, 26, aod ? edge : f, aod)
  tile(c, 186, 260, 294, 363, 34, b, aod)
  icon(c, 'steps', 111, 290, 33, light, bg)
  reading(c, steps != null && steps > 99999 ? '99999+' : steps, 111, 331, 31, fg, 111)
  const h = aod ? b : purple
  icon(c, 'heart', 240, 291, 29, h, b)
  reading(c, heart, 240, 330, heart >= 100 ? 28 : 30, h, 68)
  const night = model.minute >= 1140 || model.minute < 390
  if (temp != null) icon(c, night ? 'moon' : 'sky', 368, 292, 36, light, bg)
  else icon(c, 'therm', 368, 292, 35, '#898991', bg)
  reading(c, temp == null ? null : String(temp).replace('-', '−') + '°', 368, 331, 32, fg, 100)
}
function appointment(c, item, p, expand) {
  const [a, b, d, f, txt, ink, purple] = p
  const amount = ramp(expand, 0, 1)
  const half = 54 + 182 * amount
  c.save()
  // Use temporary geometry only for intermediate tween frames.
  tile(c, 240 - half, 260, 240 + half, 363, 34 - 7 * amount, b, false, 227, amount === 1)
  c.restore()
  const opacity = ramp(expand, 0.57, 0.99)
  if (opacity <= 0) return
  c.save()
  c.globalAlpha *= opacity
  c.translate(0, (1 - opacity) * 7)
  label(c, item.name, 240, 294, 29, purple, 326)
  const span = min(200, item.place.length * 16 + 26)
  icon(c, 'pin', 240 - span / 2 + 9, 334, 21, purple, b)
  label(c, item.place, 255, 333, 20, purple, span - 27)
  c.restore()
}
function layer(c, amount, dy, render) {
  if (amount <= 0) return
  c.save()
  c.translate(240, 311 + dy)
  c.scale(0.9 + 0.1 * amount, 0.82 + 0.18 * amount)
  c.translate(-240, -311)
  c.globalAlpha *= amount
  render()
  c.restore()
}
function draw(c, n, state = {}) {
  const { ambient = false, palette = 0, video = false, expand = 0 } = state
  const p = palettes[palette],
    [a, b, d, f, txt, ink, purple] = p
  const model = details(state),
    { minute, metrics, stamp, item } = model
  const open = ambient || !item ? 0 : expand
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#191a20'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.lineCap = 'round'
  c.lineJoin = 'round'
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  c.fillStyle = '#000'
  c.fillRect(0, 0, 480, 480)
  head(c, model, p, ambient)
  layer(c, 1 - ramp(open, 0.24, 0.77), 0, () => metricsRow(c, model, p, ambient))
  if (open > 0) appointment(c, item, p, open)
  agendaCap(c, item, p, ambient, model.second)
  c.restore()
}
function story(face, t) {
  const phase = mod(t, 15)
  const move = (a, b) => ramp(phase, a, b)
  // Three cuts. The last five seconds before the meeting play in real time.
  const seconds = phase < 4.25 ? 608 * 60 : phase < 10.25 ? 630 * 60 - 5 + (phase - 4.25) : 642 * 60
  return {
    video: true,
    time: seconds,
    expand: move(1.45, 2.08) - move(3.43, 4.05) + move(11.15, 11.7) - move(13.36, 13.88),
  }
}
async function init() {}
module.exports = { countdown, draw, init, times, story, details, agenda, timeText, palettes, samples }

// Build-time access to the original approved R2 geometry; not a runtime API.
module.exports.geometry = { tile, icon, disc, line, mark, digital, lettering, draw, paths, Path2D, createCanvas }
