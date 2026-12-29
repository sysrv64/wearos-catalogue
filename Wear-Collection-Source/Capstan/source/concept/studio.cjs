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
const tau = PI * 2
const white = '#f4f4ee',
  red = '#ff4919',
  black = '#000000',
  ash = '#88898b'
// Compact, square-shouldered display figures. Outlines on a 90 × 110 em.
const type = [
  'M44 0H46Q90 0 90 43V67Q90 110 46 110H44Q0 110 0 67V43Q0 0 44 0Z M45 26Q35 26 35 38V72Q35 84 45 84Q55 84 55 72V38Q55 26 45 26Z',
  'M4 23L36 0H69V110H31V40L4 56Z',
  'M1 41Q1 0 45 0Q89 0 89 36Q89 56 65 70L44 82H89V110H1V86Q1 72 24 58L47 44Q55 39 55 33Q55 25 45 25Q35 25 35 41Z',
  'M2 34Q2 0 45 0Q87 0 87 28Q87 46 70 52Q89 56 89 77Q89 110 45 110Q0 110 0 72H35Q35 85 45 85Q55 85 55 75Q55 66 43 66H33V44H43Q53 44 53 34Q53 25 44 25Q35 25 35 34Z',
  'M0 59L37 0H80V61H90V86H80V110H46V86H0Z M24 61H47V24Z',
  'M6 0H85V27H33L32 44Q40 36 55 36Q90 36 90 71Q90 110 45 110Q0 110 0 76H34Q35 85 45 85Q56 85 56 72Q56 59 45 59Q37 59 34 66H1Z',
  'M88 31H54Q52 24 45 24Q33 24 33 48Q41 39 57 39Q90 39 90 72Q90 110 46 110Q0 110 0 60V49Q0 0 46 0Q83 0 88 31Z M45 60Q34 60 34 73Q34 86 45 86Q56 86 56 73Q56 60 45 60Z',
  'M1 0H89V27Q56 71 56 110H17Q19 66 53 30H1Z',
  'M45 0Q86 0 86 28Q86 45 71 51Q90 58 90 77Q90 110 45 110Q0 110 0 77Q0 58 19 51Q4 45 4 28Q4 0 45 0Z M45 23Q35 23 35 33Q35 43 45 43Q55 43 55 33Q55 23 45 23Z M45 63Q34 63 34 75Q34 87 45 87Q56 87 56 75Q56 63 45 63Z',
]
function number(c, s, x, y, h, w, color, stroke = 0) {
  c.save()
  c.translate(x - w / 2, y - h / 2)
  c.scale(w / (s.length === 1 ? 90 : 185), h / 110)
  for (const n of s) {
    c.save()
    if (n === '9') {
      c.translate(90, 110)
      c.rotate(PI)
    }
    const d = type[n === '9' ? 6 : +n],
      p = (paths[d] ??= new Path2D(d))
    if (stroke) {
      c.lineWidth = (stroke * 110) / h
      c.strokeStyle = color
      c.stroke(p)
    } else {
      c.fillStyle = color
      c.fill(p, 'evenodd')
    }
    c.restore()
    c.translate(95, 0)
  }
  c.restore()
}
// Polar centres. Retreat the inner wheel when the two time arms approach.
function transmission(h, m) {
  const a = (((h % 12) + m / 60) * tau) / 12 - PI / 2,
    b = (m * tau) / 60 - PI / 2
  const arm = 146

  const separation = Math.acos(min(1, max(-1, cos(b - a))))
  const reach = 8 + 112 * ramp(separation, 1.0, 1.7)
  const x = 240 + cos(a) * reach,
    y = 240 + sin(a) * reach,
    u = 240 + arm * cos(b),
    v = 240 + arm * sin(b)
  // Opposite the short arc. Wind the calendar back through the centre at opposition.
  const p = (a + b) / 2,
    dist = -149 * Math.max(-1, Math.min(1, cos((b - a) / 2) * 9))
  const cx = 240 + cos(p) * dist,
    cy = 240 + sin(p) * dist
  const wheels = [
    { x, y, r: 94 },
    { x: u, y: v, r: 76 },
    { x: cx, y: cy, r: 62 },
  ]
  return { x, y, u, v, cx, cy, wheels }
}
// Trace the convex belt by collecting every tangent that supports all wheels.
function belt(wheels) {
  const edges = []
  for (const a of wheels)
    for (const b of wheels) {
      if (a === b) continue
      const dx = b.x - a.x,
        dy = b.y - a.y,
        l = Math.hypot(dx, dy)
      const p = Math.atan2(dy, dx) - Math.acos((a.r - b.r) / l)
      const nx = cos(p),
        ny = sin(p)
      if (wheels.some((w) => (w.x - a.x) * nx + (w.y - a.y) * ny + w.r > a.r + 1e-7)) continue
      edges.push({ a, b, p, len: Math.sqrt(l * l - (a.r - b.r) ** 2) })
    }
  const route = [],
    e0 = edges.find((e) => e.a === wheels[1])
  let e = e0,
    total = 0
  do {
    const turn = (n) => (n.p - e.p + tau) % tau
    const next = edges.filter((n) => n.a === e.b).sort((n, m) => turn(n) - turn(m))[0]
    const arc = ((next.p - e.p + tau) % tau) * e.b.r
    route.push({ ...e, arc })
    total += arc + e.len
    e = next
  } while (e !== e0 && route.length < 6)
  // Anchor the zero perforation to the outward normal of the minute wheel.
  const last = route[route.length - 1]
  const radial = Math.atan2(last.b.y - 240, last.b.x - 240)
  const phase = total - last.arc + last.b.r * ((radial - last.p + tau) % tau)
  function at(t) {
    let d = (phase + t * total) % total
    for (const { a, b, p, len, arc } of route) {
      if (d < len) return [a.x + a.r * cos(p) - d * sin(p), a.y + a.r * sin(p) + d * cos(p), p]
      d -= len
      if (d <= arc) {
        const angle = p + d / b.r
        return [b.x + b.r * cos(angle), b.y + b.r * sin(angle), angle]
      }
      d -= arc
    }
  }
  return { route, at, total }
}
function capstan(c, h, m, sec, aod, weekday, date, bead) {
  const { x, y, u, v, cx, cy, wheels } = transmission(h, m + (aod ? 0 : sec / 60))
  const { route, at } = belt(wheels)
  for (let i = 0; i < 60; i++) {
    const z = (i * tau) / 60
    if (i % 5 === 0) {
      c.save()
      c.translate(240, 240)
      c.rotate(z)
      line(c, 0, -234, 0, -225, aod ? '#555557' : white, i ? 3 : 6)
      c.restore()
    } else if (!aod) disc(c, 240 + 230 * cos(z), 240 + 230 * sin(z), 1.55, '#777779')
  }
  c.beginPath()
  for (const { a, b, p, arc } of route) {
    c.lineTo(a.x + a.r * cos(p), a.y + a.r * sin(p))
    c.arc(b.x, b.y, b.r, p, p + arc / b.r)
  }
  c.closePath()
  if (!aod) {
    c.fillStyle = '#202022'
    c.fill()
    c.lineWidth = 2
    c.strokeStyle = '#444447'
    c.stroke()
    for (let i = 0; i < 60; i++) {
      const [xx, yy, p] = at(i / 60)
      disc(c, xx - 10 * cos(p), yy - 10 * sin(p), i % 5 ? 2.5 : 3.2, i % 5 ? '#777779' : '#dededb')
    }
    const [tx, ty, rot] = at(sec / 60)
    shade(c, bead, () => {
      disc(c, tx - 10 * cos(rot), ty - 10 * sin(rot), 10, black)
      disc(c, tx - 10 * cos(rot), ty - 10 * sin(rot), 7.2, white)
    })
    disc(c, x, y, 72, white)
    disc(c, u, v, 54, red)
    disc(c, cx, cy, 42, black)
  } else {
    c.strokeStyle = '#383838'
    c.lineWidth = 1.4
    c.stroke()
    disc(c, x, y, 72, '#747477', 1.8)
    disc(c, u, v, 54, '#b33d20', 2)
  }
  lettering(c, weekday, cx, cy - 17, 14, aod ? ash : white, { face: 'regular', track: 45 })
  lettering(c, two(date), cx, cy + 11, 27, aod ? ash : white, { face: 'dot' })
  number(c, two(h), x, y, 62, 111, aod ? '#cccac8' : black, aod ? 2.2 : 0)
  number(c, two(m), u, v, 46, 83, aod ? '#ff6b44' : black, aod ? 1.9 : 0)
}
// Deliberate dot patterns. No sliced circles on the sides of a figure.
const bitmap = [
  '001111100 011111110 111101111 111000111 111000111 111000111 111000111 111000111 111101111 011111110 001111100',
  '000111100 001111100 011111100 111111100 100111100 000111100 000111100 000111100 000111100 000111100 000111100',
  '001111100 011111110 111111111 111000111 000001111 000111110 001111100 011110000 111111111 111111111 111111111',
  '001111100 011111110 111101111 000001111 000111110 000111110 000001111 000000111 111101111 011111110 001111100',
  '000011110 000111110 001111110 011101110 011001110 111001110 111111111 111111111 111111111 000001110 000001110',
  '011111111 011111111 011111111 011000000 111111110 111111111 111000111 000000111 111101111 011111110 001111100',
  '001111100 011111110 111101111 111000000 111111110 111111111 111000111 111000111 111101111 011111110 001111100',
  '111111111 111111111 111111111 000001110 000011110 000011100 000111100 000111100 001111000 001111000 001111000',
  '001111100 011111110 111101111 111000111 011111110 011111110 011111110 111000111 111101111 011111110 001111100',
].map((s) => s.replaceAll(' ', ''))
bitmap.push([...bitmap[6]].reverse().join(''))
function halftone(c, t, x, y) {
  c.beginPath()
  for (let k = 0; k < 2; k++) {
    const bits = bitmap[t[k]]
    for (let i = 0; i < 99; i++)
      if (bits[i] === '1') {
        const px = x + (k - 0.5) * 138 + ((i % 9) - 4) * 14.1,
          py = y + (floor(i / 9) - 5) * 14.95
        c.moveTo(px + 6.35, py)
        c.arc(px, py, 6.35, 0, tau)
      }
  }
  c.fillStyle = white
  c.fill()
}
function raster(c, h, m, sec, aod, weekday, date) {
  let cut = 69 + (342 * sec) / 60
  function rows(color, w = 0) {
    number(c, two(h), 240, 151, 164, 266, color, w)
    number(c, two(m), 240, 329, 164, 266, color, w)
  }
  if (aod) {
    rows('#bcbcb9', 2.1)
  } else {
    c.save()
    c.beginPath()
    c.rect(0, cut + 4, 480, 480)
    c.clip()

    halftone(c, two(h), 240, 151)
    halftone(c, two(m), 240, 329)
    c.restore()
    c.save()
    c.beginPath()
    c.rect(0, 0, 480, cut - 4)
    c.clip()
    rows(white)
    c.restore()
    const chord = Math.sqrt(217 ** 2 - (cut - 240) ** 2)
    line(c, 240 - chord, cut, 240 + chord, cut, red, 4)
    disc(c, 240 - chord, cut, 6, red)
    disc(c, 240 + chord, cut, 6, red)
  }
  lettering(c, weekday + ' ' + two(date), 240, 42, 20, aod ? ash : white, { face: 'dot', track: 40 })
  if (!aod) lettering(c, two(floor(sec)), 240, 440, 23, red)
}
const names = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const times = { Capstan: 10 * 3600 + 9 * 60 + 38, Raster: 20 * 3600 + 48 * 60 + 30 }
function draw(
  c,
  n,
  {
    face = 'Capstan',
    time = times[face],
    ambient = 0,
    weekday = 'MON',
    date = 28,
    video = false,
    bead = 1,
  } = {},
) {
  const h = floor(time / 3600) % 24,
    m = floor(time / 60) % 60,
    sec = time % 60
  c.save()
  c.scale(n / 480, n / 480)
  c.clearRect(0, 0, 480, 480)
  if (video) {
    c.fillStyle = '#111113'
    c.fillRect(0, 0, 480, 480)
  }
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  const single = (aod) => {
    c.fillStyle = black
    c.fillRect(0, 0, 480, 480)
    ;(face === 'Capstan' ? capstan : raster)(c, h, m, sec, aod, weekday, date, bead)
  }
  if (ambient < 1) single(false)
  if (ambient > 0) shade(c, ambient, () => single(true))
  c.restore()
}

// The reel retimes one minute, then demonstrates the winding geometry and AOD.
function story(face, t) {
  const ambient = ramp(t, 11.35, 12.05) * (1 - ramp(t, 14.05, 14.9))
  if (face === 'Raster') return { face, video: true, time: times.Raster + 60 * min(1, t / 11), ambient }
  const zoom = ramp(t, 5.7, 11.25)
  const bead = 1 - ramp(t, 5.2, 5.7) + ramp(t, 11.25, 11.5)
  return { face, video: true, time: times.Capstan + 60 * min(t / 5.7, 1) + 3540 * zoom, ambient, bead }
}
module.exports = { draw, transmission, times, belt, story }
