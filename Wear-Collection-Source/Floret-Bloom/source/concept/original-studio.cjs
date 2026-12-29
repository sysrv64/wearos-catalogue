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
const { abs, atan2 } = Math
const palettes = [
  ['#b19afb', '#e6deff', '#ffea98', '#342068'],
  ['#ff88b5', '#ffd6e8', '#e3fb98', '#57173a'],
  ['#64d9ac', '#c2ffed', '#fff0ad', '#0e4434'],
  ['#ffab78', '#ffdcc7', '#b5f8f1', '#742f23'],
]
function pol(a, r) {
  return [sin(a) * r, -cos(a) * r]
}
function glyph(c, ch, x, y, w, h, col) {
  let [d, [l, b, r, t]] = letters.main[ch]
  c.save()
  c.translate(x, y)
  c.scale(w / (r - l), -h / (t - b))
  c.translate(-(l + r) / 2, -(t + b) / 2)
  c.fillStyle = col
  c.fill((paths[d] ??= new Path2D(d)))
  c.restore()
}
// The leading lobe always points along local -Y. Sample the cubic pen
// strokes in polar coordinates so the second marker has a true bearing.
const res = 1440,
  profiles = {}
const mix = (a, b, t) => a + (b - a) * t
function profile(n) {
  if (profiles[n]) return profiles[n]
  const R = 123,
    high = 162,
    low = n === 2 ? 58 : R - 39 * min(1, 8 / n)
  const d = PI / n,
    points = [[0, -high]]
  function curve(b, c, d) {
    const a = points.at(-1)
    for (let j = 1; j <= 172; j++) {
      const u = j / 172,
        v = 1 - u
      points.push(
        [0, 1].map(
          (i) => a[i] * v * v * v + 3 * b[i] * u * v * v + 3 * c[i] * u * u * v + d[i] * u * u * u,
        ),
      )
    }
  }
  if (n === 1) {
    // One drop with a single maximum and a smooth, generous heel.
    return (profiles[n] = Array.from({ length: res }, (_, i) => {
      const f = (1 + cos((i * tau) / res)) / 2
      return 91 + 6 * f + 65 * f ** 3.34
    }))
  } else {
    const a = min(1.28, d) * R * (n === 2 ? 0.565 : n === 3 ? 0.535 : n === 4 ? 0.656 : 0.693),
      b = min(1.34, d) * low * 0.295
    function handle(angle, r, t) {
      return [r * sin(angle) + t * cos(angle), -r * cos(angle) + t * sin(angle)]
    }
    for (let k = 0; k < n; k++) {
      const from = k * 2 * d,
        mid = from + d,
        to = mid + d,
        left = k === 0 ? high : R,
        right = k === n - 1 ? high : R
      curve(handle(from, left, a), handle(mid, low, -b), pol(mid, low))
      curve(handle(mid, low, b), handle(to, right, -a), pol(to, right))
    }
  }
  const polar = points.map(([x, y], i) => [
    i === points.length - 1 ? tau : mod(atan2(x, -y), tau),
    Math.hypot(x, y),
  ])
  let pos = 1,
    result = []
  for (let j = 0; j < res; j++) {
    let bearing = (j * tau) / res
    while (polar[pos][0] < bearing) pos++
    const [x, r0] = polar[pos - 1],
      [y, r1] = polar[pos]
    result.push(mix(r0, r1, (bearing - x) / (y - x)))
  }
  return (profiles[n] = result)
}
function radius(n, a) {
  const data = profile(n),
    s = (mod(a, tau) * res) / tau,
    j = floor(s)
  return mix(data[j % res], data[(j + 1) % res], s - j)
}
function bloom(from, to, t, a) {
  if (from === to || t >= 1) return radius(to, a)
  const x = abs(mod(a + PI, tau) - PI)
  if (abs(from - to) === 1) {
    // Pair the existing lobes on each side of the long one. The bud
    // opposite the hour pointer divides, or a new tip rises from a valley.
    const f = t * t * (3 - 2 * t),
      amount = mix(from, to, f)
    const k = x * amount
    const p = radius(from, min(PI, k / from)),
      q = radius(to, min(PI, k / to))
    return mix(p, q, f) + sin(t * PI) * sin(t * PI * 2.8) * 3 * (x / PI)
  }
  // Noon resets to one drop. Ease through a tighter, quieter outline.
  const q = ramp(t, 0, 1)
  return mix(radius(from, x), radius(to, x), q) - sin(q * PI) * 9 * (1 - cos(x)) * 0.5
}
function twinkle(c, a, r, size, ink) {
  c.save()
  c.translate(...pol(a, r))
  c.rotate(0.085 * sin(4 * a))
  c.beginPath()
  c.moveTo(0, -size)
  for (let j = 0; j < 4; j++) {
    const h = (j * PI) / 2
    const point = (x, y) => [size * (x * cos(h) - y * sin(h)), size * (x * sin(h) + y * cos(h))]
    c.bezierCurveTo(...point(0.164, -0.32), ...point(0.32, -0.164), ...point(1, 0))
  }
  c.closePath()
  c.lineJoin = 'round'
  c.lineWidth = 6.6
  c.strokeStyle = '#000'
  c.stroke()
  c.fillStyle = ink
  c.fill()
  c.restore()
}
const times = { Floret: 10 * 3600 + 9 * 60 + 22.5 }
const turn = (a) => mod(a + PI, tau) - PI
const hourCount = (t) => mod(floor(t / 3600), 12) || 12
function pose(state) {
  const { time = times.Floret, ambient = false, previous, phase } = state
  const t = ambient ? floor(time / 60) * 60 : time
  const hour = (mod(t, 43200) * tau) / 43200,
    minute = (mod(t, 3600) * tau) / 3600,
    second = (mod(t, 60) * tau) / 60
  const to = hourCount(t),
    from = hourCount(previous ?? t - 3600)
  const progress = ambient ? 1 : (phase ?? clamp(mod(t, 3600) / 1.16))
  if (state.sequence && !ambient) return state.sequence
  return { hour, minute, second, from, to, progress }
}
function draw(c, n, state = {}) {
  const { ambient = false, palette = 0, video = false } = state,
    p = palettes[palette]
  const { hour, minute, second, from, to, progress } = pose(state)
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#22212a'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.translate(240, 240)
  c.lineCap = 'round'
  c.lineJoin = 'round'
  c.beginPath()
  c.arc(0, 0, 240, 0, tau)
  c.clip()
  c.fillStyle = '#000'
  c.fillRect(-240, -240, 480, 480)
  shade(c, ambient ? 0.72 : 1, () => {
    for (let i = 0; i < 12; i++) {
      const a = (i * tau) / 12
      if (i % 3 === 0) {
        const [x, y] = pol(a, 203)
        if (i === 0) {
          glyph(c, '1', x - 19.2, y, 24, 42, p[1])
          glyph(c, '2', x + 12.5, y, 34.5, 42, p[1])
        } else glyph(c, String(i), x, y, 37, 44, p[1])
      } else disc(c, ...pol(a, 204), ambient ? 5.5 : 8, p[1])
    }
  })
  const shape = (a) => bloom(from, to, progress, a)
  c.save()
  c.rotate(hour)
  c.beginPath()
  for (let i = 0; i < res; i++) {
    let a = (i * tau) / res
    const [x, y] = pol(a, shape(a))
    if (!i) c.moveTo(x, y)
    else c.lineTo(x, y)
  }
  c.closePath()
  if (ambient) {
    c.lineWidth = 3.3
    c.strokeStyle = p[0]
    c.stroke()
    line(c, 0, 0, 0, -128, p[0], 26)
    line(c, 0, 0, 0, -128, '#000', 18)
  } else {
    c.fillStyle = p[0]
    c.fill()
    line(c, 0, 0, 0, -128, p[3], 28)
  }
  c.restore()
  if (!ambient) {
    const edge = shape(second - hour),
      r = edge + 9 * (1 - ramp(edge, 123, 160))
    const separation = abs(turn(second - minute)) * r
    const size = 17.5 * ramp(separation, 6, 29)
    if (size > 0.25) twinkle(c, second, r, size, p[2])
  }
  c.save()
  c.rotate(minute)
  if (ambient) line(c, 0, 0, 0, -161, '#000', 17)
  line(c, 0, 0, 0, -161, p[2], ambient ? 9 : 17)
  disc(c, 0, 0, ambient ? 16 : 21, p[2])
  disc(c, 0, 0, ambient ? 7 : 8, ambient ? '#000' : p[3])
  c.restore()
  c.restore()
}
async function init() {}

// The reel moves through twelve selected readings. Interpolate the short
// distances between stops instead of spinning the minute hand at time-lapse speed.
function tween(first, last, f, elapsedSeconds) {
  const a = pose({ time: first }),
    b = pose({ time: last })
  const turnEase = ramp(f, 0, 0.86) + 0.022 * sin(PI * ramp(f, 0.7, 1))
  return {
    hour: a.hour + turn(b.hour - a.hour) * turnEase,
    minute: a.minute + turn(b.minute - a.minute) * ramp(f, 0.05, 0.94),
    second: (elapsedSeconds * tau) / 60,
    from: a.to,
    to: b.to,
    progress: ramp(f, 0.065, 1),
  }
}
function story(face, t) {
  const t0 = times.Floret
  const play = mod(t, 15)
  const slot = 1.082,
    offset = play - 1.22
  const step = max(0, min(11, floor(offset / slot)))
  const f = clamp((offset - step * slot) / 0.805)
  const stamp = (i) => ((10 + i) % 12 || 12) * 3600 + mod(9 + 5 * i, 60) * 60 + 22.5
  const first = stamp(step),
    last = stamp(step + 1)
  const seq = tween(first, last, f, (t0 % 60) + play * 4)
  return { video: true, sequence: seq, time: f < 0.5 ? first : last }
}
async function init() {}
module.exports = { draw, times, pose, init, bloom, profile, hourCount, story, tween }
