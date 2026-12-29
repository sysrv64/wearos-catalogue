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
  black = '#000000'
const names = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const times = { Pluck: 10 * 3600 + 9 * 60 + 19.99 }
const pitch = tau / 60
function path(c, d, ink, w = 0) {
  const s = (paths[d] ??= new Path2D(d))
  if (w) {
    c.lineWidth = w
    c.strokeStyle = ink
    c.stroke(s)
  } else {
    c.fillStyle = ink
    c.fill(s, 'evenodd')
  }
}
function mod(x, n) {
  return ((x % n) + n) % n
}
function mix(a, b, f) {
  const p = [1, 3, 5].map((i) =>
    Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - f) + parseInt(b.slice(i, i + 2), 16) * f),
  )
  return 'rgb(' + p.join(',') + ')'
}
// Twelve hour marks. Six lobes vary the free length of the reeds.
const tip = 207
const lengthOf = (i) => 30 + 62 * (0.5 + 0.5 * cos((tau * i) / 10))
function drive(t, i) {
  const age = mod(t - i + 30, 60) - 30,
    length = lengthOf(i)
  const amplitude = i % 5 === 0 ? 11.5 : 10.2
  const duration = amplitude / (tip * pitch)
  // The pick draws the reed with it before release. Long reeds settle more slowly.
  const frequency = 3.9 + (4.8 * (92 - length)) / 62
  const damping = 4.1 + 0.52 * (frequency - 3.9)
  const w = tau * frequency
  const bend =
    age < 0
      ? clamp(1 + age / duration)
      : Math.exp(-damping * age) *
        (cos(w * age) + (damping / w) * sin(w * age)) *
        (1 - ramp(age, 0.94, 1.26))
  const light = age < 0 ? ramp(age, -duration, 0) : Math.exp(-0.81 * age) * (1 - ramp(age, 4, 5))
  return { age, length, deflection: amplitude * bend, light }
}
// Integrate the bearing of an inextensible cantilever in local coordinates.
// The derivative of the cubic end-load profile vanishes at the fixed root.
function spine(length, d) {
  const steps = 16,
    ds = length / steps
  let x = 0,
    y = length - tip
  const p = [[x, y]]
  for (let j = 0; j < steps; j++) {
    const s = (j + 0.5) / steps,
      dx = (1.5 * s * (2 - s) * d) / length
    x += ds * dx
    y -= ds * Math.sqrt(1 - dx * dx)
    p.push([x, y])
  }
  return p
}
function harp(c, time, aod, action, touch) {
  for (let i = 0; i < 60; i++) {
    c.save()
    c.rotate(pitch * i)
    const { length, deflection: delta, light: glow } = drive(time, i)
    let deflection = delta * action,
      light = glow * action
    if (touch && touch.has(i)) {
      const impulse = touch.get(i)
      const wave = drive(i + impulse.age, i)
      if (Math.abs(deflection) < Math.abs(wave.deflection) * 0.56)
        deflection = wave.deflection * 0.56 * impulse.dir
      light = max(light, 1 - ramp(impulse.age, 0, 1.25))
    }
    const major = i % 5 === 0
    const ink = major ? white : '#626368'
    if (aod) {
      line(
        c,
        0,
        -tip + length * (major ? 0.86 : 0.58),
        0,
        -tip,
        major ? '#b9b9b6' : '#55565a',
        major ? 4.5 : 2.2,
      )
    } else {
      c.beginPath()
      c.moveTo(0, length - tip)
      if (!deflection) c.lineTo(0, -tip)
      else for (const [x, y] of spine(length, deflection)) c.lineTo(x, y)
      c.strokeStyle = light ? mix(ink, red, light) : ink
      c.lineWidth = major ? 10 : 6.8
      c.stroke()
    }
    c.restore()
  }
}
// The flexible nose lifts over the reed after releasing it.
function pick(c, time) {
  const phase = mod(time, 1)
  const lift = ramp(phase, 0, 0.055) * (1 - ramp(phase, 0.23, 0.47))
  c.save()
  c.rotate(pitch * time)
  const end = 196 + 14 * lift
  c.beginPath()
  c.moveTo(-3, -end - 2)
  c.quadraticCurveTo(0, -end + 4, 3, -end - 2)
  c.lineTo(15, -224)
  c.quadraticCurveTo(18, -233, 8, -233)
  c.lineTo(-8, -233)
  c.quadraticCurveTo(-18, -233, -15, -224)
  c.closePath()
  c.fillStyle = red
  c.fill()
  disc(c, 0, -221.5, 5.2, black)
  c.restore()
}
// Two orange jaws leave a clear central path when the hands meet.
function joint(t) {
  const h = ((t % 43200) / 43200) * tau,
    m = ((t % 3600) / 3600) * tau
  const sep = Math.acos(min(1, max(-1, cos(h - m))))
  const open = 1 - ramp(sep, 0, 0.72)
  return { h, m, open }
}
function hands(c, time, aod) {
  const { h, m, open } = joint(time)
  c.save()
  c.rotate(h)
  for (const side of [-1, 1]) {
    c.save()
    c.scale(side, 1)
    c.rotate(open * 0.18)
    const jaw = 'M2.1 -4 L2.1 -111 L8 -111 Q25 -111 25 -94 L25 0 Q25 15 2.1 16 Z'
    path(c, jaw, black, 6)
    path(c, jaw, black)
    path(c, jaw, aod ? '#ff6235' : red, aod ? 2.4 : 0)
    if (!aod)
      for (let i = 0; i < 2; i++)
        for (let j = 0; j < 4; j++) disc(c, 9 + i * 9, -91 + j * 9.5, 2.75, black)
    c.restore()
  }
  c.restore()
  c.save()
  c.rotate(m)
  const minute = 'M-9 0 L-9 -150 L0 -163 L9 -150 L9 0Z'
  path(c, minute, black, 8)
  path(c, minute, black)
  path(c, minute, white, aod ? 2.3 : 0)
  c.restore()
  disc(c, 0, 0, 26, black)
  disc(c, 0, 0, 15, white, aod ? 2 : 0)
  disc(c, 0, 0, 5.7, black)
}
// Choose a free sector for the calendar. Keep the print horizontal.
function dateSlot(t) {
  const { h, m } = joint(t)
  const sites = [PI, 0, PI / 2, PI * 1.5]
  function margin(angle) {
    return min(
      Math.acos(Math.cos(h - angle)) - (Math.abs(cos(angle)) > 0.5 ? 1.26 : 1.15),
      Math.acos(Math.cos(m - angle)) - (Math.abs(cos(angle)) > 0.5 ? 0.87 : 0.73),
    )
  }
  const at = sites.find((a) => margin(a) > 0) ?? sites.sort((a, b) => margin(b) - margin(a))[0]
  return [Math.round(sin(at) * 79), Math.round(-cos(at) * 79), margin(at)]
}
function dateStamp(c, t, aod, weekday, date) {
  const [x, y] = dateSlot(t),
    ink = aod ? '#bababa' : white
  if (x) {
    lettering(c, weekday, x, y - 15, 16, ink, { track: 42 })
    lettering(c, two(date), x, y + 12, 22, ink, { track: 42 })
  } else lettering(c, weekday + ' ' + two(date), x, y, 19, ink, { track: 42 })
}
function draw(
  c,
  n,
  {
    time = times.Pluck,
    ambient = 0,
    weekday = 'TUE',
    date = 29,
    video = false,
    action = 1,
    touch = null,
    detail = false,
  } = {},
) {
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#151517'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  if (detail) {
    c.scale(3.1, 3.1)
    c.translate(-145, -94)
  }
  c.beginPath()
  c.arc(0, 0, 240, 0, tau)
  c.clip()
  function paint(aod) {
    const t = aod ? floor(time / 60) * 60 : time
    c.fillStyle = black
    c.fillRect(-240, -240, 480, 480)
    harp(c, t, aod, action, touch)
    dateStamp(c, t, aod, weekday, date)
    hands(c, t, aod)
    if (!aod) shade(c, action, () => pick(c, t))
  }
  if (ambient < 1) paint(false)
  if (ambient > 0) shade(c, ambient, () => paint(true))
  c.restore()
}
// Demo: normal speed, accelerated hand approach, unison, ambient view.
const meeting = (43200 * 10) / 11
function story(face, t) {
  const ref = times.Pluck
  const time = ref + min(t, 5.45) + (meeting - ref - 5.45) * ramp(t, 5.45, 10.9) + max(0, t - 10.9)
  const action = 1 - ramp(t, 5, 5.45) + ramp(t, 10.9, 11.18)
  const ambient = ramp(t, 12.3, 12.92)
  return { face, time, action, ambient, video: true }
}
module.exports = { draw, times, drive, joint, dateSlot, spine, story, meeting }
