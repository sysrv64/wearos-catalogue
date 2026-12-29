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

// The calendar fits into a zero, then a 6 or 9, then a lower 8.
// Four open glyphs share the central space instead.
const palettes = [
  ['#e6edff', '#a0b2ff', '#ffde85', '#3d2610'],
  ['#e3fbc0', '#87dfbd', '#ffb3a2', '#44212b'],
  ['#ffe1ec', '#ff90ab', '#fff0a1', '#402232'],
  ['#d6c5ff', '#a2e2ff', '#ffcbbe', '#392433'],
]
const times = { Inlay: 10 * 3600 + 9 * 60 + 55 }
const weekdays = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
const mix = (x, y, v) => x + (y - x) * v
const smooth = (x) => ramp(x, 0, 1)
function slot(s) {
  for (let options of ['0', '69', '8']) for (let i = 3; i >= 0; i--) if (options.includes(s[i])) return i
  return -1
}
function layout(minute) {
  const digits = two(floor(mod(minute, 1440) / 60)) + two(mod(minute, 60)),
    at = slot(digits)
  let boxes = []
  for (let row = 0; row < 2; row++) {
    const top = row === 0,
      key = digits.slice(row * 2, row * 2 + 2),
      hot = at >= 0 && row === floor(at / 2),
      side = hot ? at % 2 : -1
    let y = top ? 147 : 333
    let h = top ? 182 : 180
    if (at === -1) {
      y = top ? 135 : 345
      h = 155
    }
    let w = [...key].map((ch, i) => (ch === '1' ? 119 : 167))
    let gap = 11
    if (hot) {
      w[side] = digits[at] === '0' ? 201 : 182
      h = digits[at] === '0' ? 201 : 200
      w[1 - side] = key[1 - side] === '1' ? 116 : 150
      gap = -1
    }
    if (at === -1) {
      w = w.map((t) => t * 0.88)
      gap = 8
    }
    let centers = [240 - (w[1] + gap) / 2, 240 + (w[0] + gap) / 2]
    if (key === '11') {
      centers = [167, 311]
      w = [125, 125]
    }
    for (let i = 0; i < 2; i++) {
      let ch = key[i],
        holder = side === i,
        dir = top ? -1 : 1,
        sgn = i ? 1 : -1
      let height = hot && !holder ? 171 : h,
        width = w[i],
        x = centers[i],
        cy = y
      let tilt = (top ? [-8, 7] : [6, -5])[i]
      if (hot && !holder) cy -= dir * 6
      if (holder) {
        cy += dir * 1
        tilt = sgn * dir * -6
      }
      if (ch === '1') tilt = i ? 4 : -8
      if ((ch === '2' && !top) || (ch === '4' && !top) || (ch === '5' && top) || (ch === '7' && top))
        tilt = sgn * dir * 8
      if (at === -1) tilt = sgn * dir * 7
      let rad = (tilt * PI) / 180
      const corners = [
        ['2', '357'],
        ['257', '2'],
      ][row][i]
      if (corners.includes(ch) || (ch === '4' && !top)) {
        cy -= dir * 9
        x -= sgn * 5
        width -= 9
        height -= 6
      }
      if (ch === '1' && i) cy -= dir * 6
      if (!top && i && ch === '9') {
        cy += 2
        x += 6
        rad = 0.088
        width += 8
        height += 6
      }
      if (key === '10' && top && side === -1) {
        x += i ? 6 : -3
        cy += i ? -6 : 9
        rad = i ? 0.16 : -0.183
        width += i ? 14 : 11
        height += i ? 1 : 5
      }
      if (ch === '0' && holder && !top && !i) {
        cy -= 8
        x -= 7
      }
      if (ch === '4' && i) {
        width -= 5
        cy -= dir * 7
      }
      if (at === -1 && key === '11') {
        height += 7
        cy += dir * 4 + sgn * (top ? -2 : 4)
        x += sgn * 13 - (i ? 0 : 13)
        rad = sgn * (top ? 0.085 : 0.11)
      }
      if (at === -1 && i === 1 && ch === '3') {
        x -= 4
        cy -= dir * 2
      }
      if ((ch === '3' || ch === '8') && !top && at >= 0 && at < 2) {
        cy -= 3
        x -= sgn * 2
      }
      boxes.push({ x, y: cy, w: width, h: height, a: rad, d: ch })
    }
  }
  let date = { x: 240, y: 240, r: 46 }
  if (at !== -1) {
    let { x, y, w, h, d, a } = boxes[at]
    const r = d === '0' ? 50 : d === '8' ? 30 : 36
    const off = d === '0' ? 0 : d === '8' ? 0.231 : d === '6' ? 0.16 : -0.16
    date = { x: x - sin(a) * off * h, y: y + cos(a) * off * h, r }
  }
  return { boxes, at, date, digits }
}
function number(c, box, col, ambient, scale = 1) {
  const { d: ch, x, y, w, h, a } = box
  let [d, [l, b, r, t]] = letters.main[ch]
  c.save()
  c.translate(x, y)
  c.rotate(a)
  c.scale((w * scale) / (r - l), (-h * scale) / (t - b))
  c.translate(-(l + r) / 2, -(b + t) / 2)
  let p = (paths[d] ??= new Path2D(d))
  c.lineJoin = 'round'
  c.strokeStyle = '#000'
  c.lineWidth = (18 * (r - l)) / w
  c.stroke(p)
  if (ambient > 0) {
    c.strokeStyle = col
    c.lineWidth = (6.7 * (r - l)) / w
    c.stroke(p)
  }
  c.fillStyle = col
  c.fill(p)
  if (ambient > 0)
    shade(c, ambient, () => {
      c.fillStyle = '#000'
      c.fill(p)
    })
  c.restore()
}
function insert(c, b, p, day, ambient, twist = 0) {
  const { x, y, r } = b
  c.save()
  c.translate(x, y)
  c.rotate(twist)
  c.beginPath()
  for (let i = 0; i < 300; i++) {
    let a = (i * tau) / 300,
      radius = r * (1 + 0.063 * cos(a * 10))
    c.lineTo(radius * cos(a), radius * sin(a))
  }
  c.closePath()
  c.lineJoin = 'round'
  c.lineWidth = 10 + 3 * ramp(r, 36, 45)
  c.strokeStyle = '#000'
  c.stroke()
  c.fillStyle = p[2]
  c.fill()
  if (ambient > 0)
    shade(c, ambient, () => {
      c.fillStyle = '#000'
      c.fill()
      c.strokeStyle = p[2]
      c.lineWidth = 2.65
      c.stroke()
    })
  c.rotate(-twist)
  const long = ramp(r, 37, 44)
  const print = (ink) => {
    shade(c, long, () =>
      lettering(c, weekdays[day.getDay()], 0, -r * 0.38, r * 0.318, ink, { track: 22, width: r * 1.1 }),
    )
    lettering(c, String(day.getDate()), 0, r * 0.225 * long, r * (0.78 - 0.1 * long), ink, {
      track: -24,
      width: r * 1.33,
    })
  }
  shade(c, 1 - ambient, () => print(p[3]))
  shade(c, Number(ambient), () => print(p[2]))
  c.restore()
}
// Match equal arc-length samples once per pair. Phase alignment minimises
// travel. An absent counter closes to a point in its own centre.
const loops = {},
  morphs = {}
function contours(digit) {
  if (loops[digit]) return loops[digit]
  const [d, [l, b, r, t]] = letters.main[digit]
  return (loops[digit] = d
    .split('M')
    .slice(1)
    .map((outline, index) => {
      const n = index === 0 ? 320 : 96,
        raw = []
      const tokens = outline.match(/[QLZ]|-?(?:\d*\.)?\d+(?:e[-+]?\d+)?/g)
      let i = 0,
        len = 0
      const pair = () => [
        (Number(tokens[i++]) - l) / (r - l) - 0.5,
        0.5 - (Number(tokens[i++]) - b) / (t - b),
      ]
      function add(pt) {
        const prev = raw.at(-1)
        if (prev) len += Math.hypot(prev.x - pt[0], prev.y - pt[1])
        raw.push({ x: pt[0], y: pt[1], len })
      }
      add(pair())
      while (i < tokens.length) {
        let command = tokens[i++],
          pre = raw.at(-1)
        if (command === 'L') add(pair())
        else if (command === 'Q') {
          const [cx, cy] = pair(),
            [x, y] = pair()
          for (let j = 1; j <= 22; j++) {
            const u = j / 22,
              v = 1 - u
            add([pre.x * v * v + 2 * v * u * cx + u * u * x, pre.y * v * v + 2 * v * u * cy + u * u * y])
          }
        } else if (command === 'Z') add([raw[0].x, raw[0].y])
        else throw new Error('Unexpected outline command')
      }
      let pos = 1,
        pts = [],
        cx = 0,
        cy = 0
      for (let j = 0; j < n; j++) {
        const s = (len * j) / n
        while (raw[pos].len < s) pos++
        const a = raw[pos - 1],
          b = raw[pos],
          v = (s - a.len) / (b.len - a.len || 1)
        const x = mix(a.x, b.x, v),
          y = mix(a.y, b.y, v)
        pts.push({ x, y })
        cx += x
        cy += y
      }
      const area = pts.reduce(
        (acc, p, j) => acc + p.x * pts[(j + 1) % n].y - p.y * pts[(j + 1) % n].x,
        0,
      )
      if (area < 0) pts.reverse()
      return { pts, x: cx / n, y: cy / n }
    }))
}
function pairContours(a, b) {
  if (!a || !b) {
    const q = a || b
    return q.pts.map((pt) => (a ? [pt, q] : [q, pt]))
  }
  let best = Infinity,
    phase = 0,
    n = a.pts.length
  for (let j = 0; j < n; j++) {
    let cost = 0
    for (let k = 0; k < n; k += 3) {
      const p = a.pts[k],
        q = b.pts[(k + j) % n]
      cost += (p.x - q.x) ** 2 + (p.y - q.y) ** 2
    }
    if (cost < best) {
      best = cost
      phase = j
    }
  }
  return a.pts.map((p, i) => [p, b.pts[(i + phase) % n]])
}
function pairGlyphs(a, b) {
  const s = [...contours(a)],
    t = [...contours(b)]
  const result = [pairContours(s.shift(), t.shift())]
  if (s.length === 2 && t.length === 1 && Math.abs(s[1].y - t[0].y) < Math.abs(s[0].y - t[0].y))
    s.reverse()
  if (t.length === 2 && s.length === 1 && Math.abs(t[1].y - s[0].y) < Math.abs(t[0].y - s[0].y))
    t.reverse()
  for (let j = 0; j < max(s.length, t.length); j++) result.push(pairContours(s[j], t[j]))
  return result
}
function transition(c, from, to, v, box, ink) {
  let pairs = (morphs[from + to] ??= pairGlyphs(from, to))
  c.save()
  c.translate(box.x, box.y)
  c.rotate(box.a)
  c.beginPath()
  for (let contour of pairs) {
    for (let i = 0; i < contour.length; i++) {
      let [a, b] = contour[i]
      let x = mix(a.x, b.x, v) * box.w,
        y = mix(a.y, b.y, v) * box.h
      if (!i) c.moveTo(x, y)
      else c.lineTo(x, y)
    }
    c.closePath()
  }
  c.lineJoin = 'round'
  c.lineWidth = 18
  c.strokeStyle = '#000'
  c.stroke()
  c.fillStyle = ink
  c.fill('evenodd')
  c.restore()
}

function draw(c, n, state = {}) {
  const {
    time = times.Inlay,
    date = new Date(2026, 11, 29),
    ambient = false,
    video = false,
    palette = 0,
  } = state
  const p = palettes[palette]
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#1d1e22'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  c.fillStyle = '#000'
  c.fillRect(0, 0, 480, 480)
  // The receiving glyph yields slightly as the date seats itself.
  // Keep the date upright as its perimeter turns by an integral number of lobes.
  const minute = floor(time / 60),
    frame = layout(minute)
  const u = state.phase ?? (ambient || state.still ? 1 : clamp((time % 60) / 0.66))
  const before = u >= 1 ? frame : layout(state.previous ?? minute - 1)
  const { boxes, date: badge, at } = frame
  const k = ramp(u, 0.05, 0.81)
  const settle = sin(PI * ramp(u, 0.66, 1))
  const front = u < 0.36 ? before.at : at
  for (let i of [...[0, 1, 2, 3].filter((i) => i !== front), front])
    if (i >= 0) {
      let a = before.boxes[i],
        b = boxes[i],
        now = {}
      for (const prop of ['x', 'y', 'a', 'h', 'w']) now[prop] = mix(a[prop], b[prop], k)
      const z = clamp((u - 0.035 * (3 - i)) / 0.84)
      const v = ramp(z, 0.107, 0.725)
      now.d = v < 0.5 ? a.d : b.d
      if (a.d !== b.d && z < 1) {
        const curve = sin(PI * v)
        now.h *= 1 - 0.115 * curve + 0.042 * sin(PI * ramp(z, 0.68, 1))
        now.w *= 1 - 0.033 * sin(PI * ramp(z, 0.68, 1))
        now.a += 0.104 * curve
        if (v > 0 && v < 1 && !ambient) {
          transition(c, a.d, b.d, v, now, p[i >> 1])
          continue
        }
      }
      if (i === at) {
        now.h *= 1 - 0.025 * settle
        now.w *= 1 + 0.025 * settle
      }
      number(c, now, p[i >> 1], ambient)
    }
  const start = before.date
  const t = ramp(u, 0.04, 0.8),
    hop = sin(PI * t)
  const distance = Math.hypot(start.x - badge.x, start.y - badge.y)
  let flying = {
    x: mix(start.x, badge.x, t) + hop * (badge.y - start.y) * 0.19,
    y: mix(start.y, badge.y, t) - hop * abs(badge.x - start.x) * 0.23,
    r: mix(start.r, badge.r, t) * (1 - 0.14 * hop + 0.045 * settle),
  }
  insert(
    c,
    flying,
    p,
    date,
    ambient,
    (((start.x > badge.x ? -1 : 1) * tau) / 10) * (distance > 60 ? 2 : 1) * (t + settle * 0.045),
  )
  c.restore()
}
// Condensed motion study, with deliberately skipped minutes.
function story(face, t) {
  const beats = [
    [0, 609],
    [1.3, 610],
    [3.0, 611],
    [4.72, 670],
    [6.2, 671],
    [7.92, 676],
    [9.38, 678],
    [10.74, 679],
    [12.04, 680],
  ]
  let j = beats.findLastIndex((b) => t >= b[0])
  let [when, m] = beats[j]
  return {
    time: m * 60 + floor(t - when),
    video: true,
    previous: beats[max(0, j - 1)][1],
    phase: j === 0 ? 1 : clamp((t - when) / 0.81),
    ambient: ramp(t, 13.28, 13.83),
  }
}
async function init() {}
module.exports = { draw, init, times, layout, story, number, insert, lettering, transition, pairGlyphs, palettes, weekdays }
