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
  const { face = 'dot', track = 0, width = 500, scale = 1, align = 0, outline = 0 } = options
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
  c.scale(w / (s.length === 1 ? 90 : 188), h / 110)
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
    c.translate(98, 0)
  }
  c.restore()
}
const rawMotion = require('node:fs').readFileSync(__dirname + '/motion.bin')
const motion = new DataView(rawMotion.buffer, rawMotion.byteOffset, rawMotion.byteLength)
const times = { Hopper: 10 * 3600 + 24 * 60 + 27.48 }
const names = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
function beads(t) {
  const minute = floor(t / 60),
    phase = (t % 60) * 48,
    k = floor(phase),
    f = phase - k
  const a = min(2879, k) * 240,
    b = min(2879, k + 1) * 240
  function read(off) {
    return ((1 - f) * motion.getInt16(a + off, true) + f * motion.getInt16(b + off, true)) / 64
  }
  return Array.from({ length: 60 }, (_, i) => [read(i * 4), read(i * 4 + 2) * (minute % 2 ? -1 : 1)])
}
function jaw(c, side, ink, aod) {
  c.save()
  c.scale(side, 1)
  c.beginPath()
  c.moveTo(16, -27)
  c.quadraticCurveTo(16, -40, 29, -45.5)
  c.lineTo(185, -115)
  c.quadraticCurveTo(198, -121, 204, -106)
  c.arc(0, 0, 230, -Math.atan2(106, 204), Math.atan2(106, 204))
  c.quadraticCurveTo(198, 121, 185, 115)
  c.lineTo(29, 45.5)
  c.quadraticCurveTo(16, 40, 16, 27)
  c.closePath()
  if (aod) {
    c.lineWidth = 1.5
    c.strokeStyle = ink
    c.stroke()
  } else {
    c.fillStyle = ink
    c.fill()
  }
  c.restore()
}
function draw(
  c,
  n,
  { time = times.Hopper, ambient = 0, weekday = 'TUE', date = 29, video = false } = {},
) {
  const hr = floor(time / 3600) % 24,
    m = floor(time / 60) % 60
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#151517'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  c.beginPath()
  c.arc(0, 0, 240, 0, tau)
  c.clip()
  function paint(aod) {
    c.fillStyle = black
    c.fillRect(-240, -240, 480, 480)
    jaw(c, -1, aod ? '#696969' : white, aod)
    jaw(c, 1, aod ? '#a94125' : red, aod)
    number(c, two(hr), -119, 0, 82, 149, aod ? white : black, aod ? 2.4 : 0)
    number(c, two(m), 119, 0, 82, 149, aod ? red : black, aod ? 2.4 : 0)
    // Extinguish one bead layer before showing the next. Keep the figures visible.
    c.save()
    c.globalAlpha *= aod ? ramp(ambient, .48, 1) : 1 - ramp(ambient, 0, .48)
    if (!aod) {
      const points = beads(time)
      for (const [x, y] of points) {
        const dy = y * (m % 2 ? -1 : 1)
        disc(c, x, y, 9.6, dy < -46 ? '#86878a' : dy < 50 ? red : white)
      }
      const alpha = ramp(time % 60, 0.29, 0.51) * (1 - ramp(time % 60, 59.72, 60))
      shade(c, alpha, () =>
        lettering(c, weekday + ' ' + two(date), 0, m % 2 ? 202 : -202, 19, white, {
          face: 'dot',
          track: 42,
        }),
      )
    } else {
      for (const [x, y] of beads(m + 0.48)) {
        if (y < -40) disc(c, x, y, 5.3, '#646568', 1.4)
        else if (y > 40) disc(c, x, y, 4.3, '#c7c7c7')
        else disc(c, x, y, 6.4, red, 2)
      }
      lettering(c, weekday + ' ' + two(date), 0, -202, 19, '#bcbdbd', { face: 'dot', track: 42 })
    }
    c.restore()
  }
  if (ambient < 1) paint(false)
  if (ambient > 0) shade(c, ambient, () => paint(true))
  c.restore()
}
// Real-time beads at the beginning and around the reversal. The middle compresses the wait.
function story(face, t) {
  const base = times.Hopper
  let s = t
  if (t > 2.6) s += 23 * ramp(t, 2.6, 7)
  const ambient = ramp(t, 11.6, 12.2) * (1 - ramp(t, 14.15, 14.86))
  return { face, time: base + s, ambient, video: true }
}
module.exports = { draw, times, beads, story }
