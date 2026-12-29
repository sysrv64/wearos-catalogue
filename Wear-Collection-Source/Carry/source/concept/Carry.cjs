// Carry. Opposed flyback sectors on a 480-unit circular dial.
const sharp = require('sharp')
const fs = require('node:fs')
const { sin, cos, PI, floor, max, min, round, abs } = Math
const letters = require('./letters.json')
const rad = (a) => (a * PI) / 180
const sat = (t) => max(0, min(t, 1))
const smooth = (t) => sat(t) ** 2 * (3 - 2 * sat(t))
const ramp = (t, a, b) => smooth((t - a) / (b - a))
const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')
const pos = (a, r) => [240 + r * sin(rad(a)), 240 - r * cos(rad(a))]
const group = (x, d) => '<g transform="' + x + '">' + d + '</g>'
const alpha = (t, d) => (t <= 0 ? '' : t >= 1 ? d : '<g opacity="' + sat(t) + '">' + d + '</g>')
const rot = (a, x, y, s) => group('rotate(' + a + ' ' + x + ' ' + y + ')', s)
const turn = (a, s) => rot(a, 240, 240, s)
const scale = (x, y, s) => group('scale(' + x + ' ' + y + ')', s)
const move = (x, y, s) => group('translate(' + x + ' ' + y + ')', s)
const rect = (x, y, w, h, r, c) =>
  '<rect x="' +
  x +
  '" y="' +
  y +
  '" width="' +
  w +
  '" height="' +
  h +
  '" rx="' +
  r +
  '" fill="' +
  c +
  '"/>'
const circle = (x, y, r, c) => '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + c + '"/>'
const path = (d, c = 'none', s = 'none', w = 0, cap = 'round') =>
  '<path d="' +
  d +
  '" fill="' +
  c +
  '" stroke="' +
  s +
  '" stroke-width="' +
  w +
  '" stroke-linejoin="round" stroke-linecap="' +
  cap +
  '"/>'
const line = (p, q, c, w, cap) => path('M' + p + 'L' + q, 'none', c, w, cap)
const arc = (r, a, b, c, w, cap) =>
  b <= a
    ? ''
    : path(
        'M' + pos(a, r) + 'A' + r + ' ' + r + ' 0 ' + (b - a > 180 ? 1 : 0) + ' 1 ' + pos(b, r),
        'none',
        c,
        w,
        cap,
      )
const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))
function label(str, x, y, h, c, track = 0, face = 'small', limit = 500, outline = 0) {
  const raw = letters[face],
    items = Array.from(str, (ch) => raw[ch])
  let x0 = items[0][1][0],
    end = items.at(-1),
    w = items.reduce((a, v) => a + v[2] + track, 0) - track - end[2] + end[1][2] - x0
  let k = min(h / raw.H[1][3], limit / w),
    dx = -x0
  return move(
    x - (w * k) / 2,
    y + raw.H[1][3] * 0.5 * k,
    scale(
      k,
      -k,
      items
        .map(([d, b, advance]) => {
          const out = d ? move(dx, 0, outline ? path(d, 'none', c, outline / k) : path(d, c)) : ''
          dx += advance + track
          return out
        })
        .join(''),
    ),
  )
}
const mix = (a, b, t) =>
  '#' +
  rgb(a)
    .map((x, i) =>
      round(x + (rgb(b)[i] - x) * sat(t))
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')
const ring = (x, y, r, c, w) =>
  '<circle cx="' +
  x +
  '" cy="' +
  y +
  '" r="' +
  r +
  '" fill="none" stroke="' +
  c +
  '" stroke-width="' +
  w +
  '"/>'
const wrap = (x, n) => ((x % n) + n) % n

const two = (i) => String(wrap(i, 60)).padStart(2, '0')
const palettes = [
  ['#F0F4FF', '#B6E7FF', '#B6B3FF', '#8394CC', '#333954'],
  ['#FFF6E4', '#FFE4AC', '#BADEFF', '#A69FB9', '#383344'],
  ['#FFFFFF', '#F1F5FF', '#D3D7E5', '#9BA3B4', '#343944'],
]
const cloud = (c, d) =>
  circle(-3, -5, 6.8, d) +
  path('M-7 8A5 5 0 0 1 -7 -2A8 8 0 0 1 8 -1A4.6 4.6 0 0 1 8 8Z', c, 'black', 1.5)
const lerp = (a, b, t) => a + (b - a) * t
const hourAngle = (x) => -67 + (134 * x) / 11
const minuteAngle = (x) => 247 - (134 * x) / 60
const calendar = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
function reading(t) {
  const h = floor(t / 3600),
    m = wrap(floor(t / 60), 60)
  return { h: wrap(h - 1, 12) + 1, m, sec: wrap(t, 60) }
}
function drive(time, animate = true) {
  const next = reading(time),
    prev = reading(time - 60)
  const changed = prev.h !== next.h
  const p = animate ? ramp(next.sec, 0, changed ? 0.54 : 0.26) : 1
  const q = animate && changed ? ramp(next.sec, 0.1, 0.5) : 1
  // Complete the trip to the last graduation before releasing the lever.
  const advance = animate && next.m === 59 ? ramp(next.sec, 59.6, 60) : 0
  const upper = hourAngle(lerp(prev.h, next.h, q) - 1)
  const lower = minuteAngle(lerp(changed ? 60 : prev.m, next.m, p) + advance)
  return { prev, next, p, q, upper, lower, changed }
}
function register(sec, animate, colors) {
  const [ink, ice, iris, mid, dim] = colors
  let out = ''
  // A tooth lights every second. On the tenth it contracts radially
  // while short pieces of arc grow sideways to join its neighbours.
  for (let i = 0; i < 6; i++) {
    const a = i * 60 + 6
    const elapsed = sec - 10 * i
    const reset = animate && sec < 0.48
    const base = reset ? 10 : elapsed
    const clear = reset ? ramp(sec, 0.042 * (5 - i), 0.042 * (5 - i) + 0.24) : 0
    const seal = reset ? 1 - clear : animate ? ramp(base, 10, 10.32) : Number(base >= 10)
    if (seal >= 1) out += arc(214, a, a + 48, ice, 8.4)
    else {
      for (let k = 0; k < 10; k++) {
        const angle = a + (48 * k) / 9,
          size = k === 0 || k === 9 ? 7 : 5
        const amount = reset ? 1 - clear : animate ? ramp(base, k + 1, k + 1.15) : Number(base >= k + 1)
        const color = mix(mid, ice, amount)
        const half = lerp(size, 0, seal)
        if (half > 0.02)
          out += line(pos(angle, 214 - half), pos(angle, 214 + half), color, lerp(4.2, 8.4, seal))
        if (seal > 0)
          out += arc(
            214,
            angle - (k === 0 ? 0 : 2.72) * seal,
            angle + (k === 9 ? 0 : 2.72) * seal,
            color,
            lerp(4.2, 8.4, seal),
          )
      }
    }
    if (i % 3 === 0)
      out += turn(
        60 * i,
        path('M232 19H248Q250 19 248 22L242 30Q240 32 238 30L232 22Q230 19 232 19', ink) +
          circle(240, 23, 2.65, 'black'),
      )
    else out += circle(...pos(i * 60, 214), 3.3, iris)
  }
  return out
}
// A virtual telescoping pointer stays in contact with the circular
// graduation track from its offset pivot.
function pointer(a, shift, tint, hollow, ambient) {
  const base = [240, 240 + shift],
    target = pos(a, 150)
  const n = Math.hypot(target[0] - base[0], target[1] - base[1])
  const at = (back) => base.map((v, i) => lerp(v, target[i], 1 - back / n))
  const tip = at(hollow ? 19 : 11)
  const w = hollow ? 15 - ambient * 2 : 7 - ambient * 2
  let s = line(base, tip, tint, w)
  if (hollow) s += line(base, tip, 'black', w - 7 + ambient * 2)
  else
    s +=
      circle(...at(6), 8.5, 'black') +
      line(at(16), at(6), tint, w) +
      circle(...at(6), 5.3 - ambient, tint)
  s +=
    circle(...base, 10.2, 'black') + ring(...base, 7, tint, 4 - ambient) + circle(...base, 4.8, 'black')
  return s
}
function frame({
  time = 36574,
  theme = 0,
  ambient = 0,
  animate = false,
  day = 28,
  weekday = 0,
  temperature = 4,
  low = -2,
  high = 8,
} = {}) {
  const active = 1 - ambient
  if (ambient === 1) {
    time = floor(time / 60) * 60
    animate = false
  }
  const { prev, next, q, upper, lower } = drive(time, animate)
  const colors = palettes[theme]
  const [paper, cold, purple, mid, dim] = colors
  const ink = mix(paper, mid, 0.77 * ambient),
    ice = mix(cold, mid, 0.32 * ambient),
    iris = mix(purple, mid, 0.25 * ambient)
  let s = active > 0 ? alpha(active, register(next.sec, animate, colors)) : ''
  // The empty edge of the ambient dial retains just six fine alignment marks.
  if (ambient > 0)
    s += alpha(
      ambient,
      seq(6, (i) => line(pos(i * 60, 207), pos(i * 60, 217), mid, 2.5)),
    )
  for (let i = 0; i < 12; i++) {
    const a = hourAngle(i)
    const weight = lerp(Number(i === prev.h - 1), Number(i === next.h - 1), q)
    const center = pos(a, 179)
    if (weight > 0) {
      s += alpha(weight * active, circle(...center, 16, ice))
      s += alpha(weight * ambient, ring(...center, 16, ice, 2))
    }
    s += label(String(i + 1), ...center, 16.4, mix(ink, '#101320', weight * active), -20, 'index', 23)
    s += line(pos(a, 143), pos(a, 156), ice, 3.6 - ambient)
    if (i < 11 && active > 0)
      s += alpha(
        active,
        seq(4, (k) => {
          let j = hourAngle(i + (k + 1) / 5)
          return line(pos(j, 148), pos(j, 155), mid, 2.55)
        }),
      )
  }
  for (let i = 0; i <= 60; i++) {
    const a = minuteAngle(i)
    if (i % 10 === 0) s += label(String(i).padStart(2, '0'), ...pos(a, 178), 16.4, ink, -40, 'code')
    else if (i % 5 === 0) s += circle(...pos(a, 178), 3.2 - ambient, iris)
    s += line(
      pos(a, i % 5 === 0 ? 142 : 148 + ambient * 2),
      pos(a, 156),
      i % 5 === 0 ? iris : mix(mid, dim, ambient * 0.5),
      i % 5 === 0 ? 3.6 - ambient : 2.55 - 0.7 * ambient,
    )
  }
  s += pointer(upper, -51, ice, true, ambient) + pointer(lower, 51, iris, false, ambient)
  // Use the same anchor for both displays while their glyph widths change.
  const text = ({ h, m }, dy) =>
    label(two(h) + ':' + two(m), 240, 240 + dy, 48, mix(paper, '#BBC3CC', ambient), -41, 'lens', 204)
  const swap = animate ? ramp(next.sec, 0, 0.24) : 1
  s += alpha(1 - swap, text(prev, -swap * 6)) + alpha(swap, text(next, (1 - swap) * 6))
  s += move(
    73,
    240,
    label(calendar[weekday], 0, -19, 15, iris, 0, 'small', 50) +
      alpha(active, rect(-24, 0, 48, 34, 17, iris)) +
      label(String(day), 0, 17, 19, mix('#050712', iris, ambient), -14, 'index', 35),
  )
  s += move(
    405,
    240,
    move(0, -15, scale(1.34, 1.34, cloud(ice, iris))) +
      label(String(temperature) + '°', 2, 18, 20, ink, 0, 'small', 52),
  )
  // Monday to Sunday on the left. Daily temperature range on the right.
  if (active > 0) {
    s += alpha(
      active,
      seq(7, (i) =>
        circle(...pos(284 - (i * 28) / 6, 124), i === weekday ? 4.3 : 2.35, i === weekday ? iris : mid),
      ),
    )
    const a = high > low ? 104 - 28 * sat((temperature - low) / (high - low)) : 90
    s += alpha(
      active,
      arc(124, 76, 104, dim, 3) +
        arc(124, a, 104, ice, 3) +
        circle(...pos(a, 124), 6, 'black') +
        circle(...pos(a, 124), 4, ice),
    )
  }
  return s
}
// Two real-time shots. The first shows one group sealing at 40 seconds.
// At 12:59:59 both hands approach the right endpoints, then fly back.
function story(t) {
  if (t < 7.3)
    return {
      time: 36576.5 + t,
      ambient: 1 - ramp(t, 0.45, 1.4),
      opacity: 1 - ramp(t, 6.98, 7.3),
      animate: true,
    }
  return {
    time: 13 * 3600 + (t - 10.8),
    ambient: ramp(t, 13.45, 14.48),
    opacity: ramp(t, 7.3, 7.62),
    animate: true,
  }
}
function svg(opt = {}, n = 480) {
  if (typeof opt === 'number') opt = story(opt)
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    n +
    '" height="' +
    n +
    '" viewBox="0 0 480 480">' +
    circle(240, 240, 240, '#000000') +
    alpha(opt.opacity ?? 1, frame(opt)) +
    '</svg>'
  )
}
const { spawn } = require('node:child_process')
const { once } = require('node:events')
async function still(seconds, file) {
  await sharp(Buffer.from(svg(seconds, 3600)))
    .resize(2400)
    .png()
    .toFile(file)
}
async function movie() {
  const fps = 60,
    frames = 15 * fps,
    size = 1440,
    chunk = 5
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
    'Carry.mp4',
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  sharp.concurrency(1)
  let last, buffer
  const render = (t) => {
    const opt = story(t)
    const key = svg(opt, size)
    if (last !== key) {
      last = key
      buffer = sharp(Buffer.from(key)).ensureAlpha().raw().toBuffer()
    }
    return buffer
  }
  for (let i = 0; i < frames; i += chunk) {
    const batch = await Promise.all(
      Array.from({ length: Math.min(chunk, frames - i) }, (_, j) => render((i + j) / fps)),
    )
    for (const raw of batch) if (!proc.stdin.write(raw)) await once(proc.stdin, 'drain')
    if (i % 120 === 0) console.log('Frame', i, 'of', frames)
  }
  proc.stdin.end()
  if ((await result)[0]) throw Error('FFmpeg could not finish encoding')
}
async function main() {
  if (process.argv[2] === '--frame') {
    const t = Number(process.argv[3])
    if (!(t >= 0 && t <= 15)) throw Error('Specify a time from 0 to 15 seconds.')
    return still(t, 'Carry-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Ivory: { theme: 1 },
    Mono: { theme: 2 },
    'Mono-AOD': { theme: 2, ambient: 1 },
    'Ivory-AOD': { theme: 1, ambient: 1 },
    Before: { time: 13 * 3600 - 1 },
    After: { time: 13 * 3600 },
  })) {
    await still(options, 'Carry-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Carry-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, drive, reading, hourAngle, minuteAngle }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
