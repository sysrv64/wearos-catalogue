// Turnpoint. A return-time instrument on a 480 unit dial.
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
const gap = (a, b) => abs(wrap(a - b + 180, 360) - 180)
const two = (i) => String(wrap(i, 60)).padStart(2, '0')
const palettes = [
  ['#F0F4FF', '#B6E7FF', '#B6B3FF', '#8394CC', '#333954'],
  ['#FFF6E4', '#FFE4AC', '#BADEFF', '#A69FB9', '#383344'],
  ['#FFFFFF', '#F1F5FF', '#D3D7E5', '#9BA3B4', '#343944'],
]
const heart = (c) => path('M0 7C-2 5 -9 1 -9 -4C-9 -9 -3 -11 0 -7C3 -11 9 -9 9 -4C9 1 2 5 0 7Z', c)
const battery = (c) =>
  rect(-5, -7.2, 10, 15.5, 1.6, c) +
  rect(-2.3, -9.2, 4.6, 3, 0.6, c) +
  path('M1 -6L-2.5 1H-.4L-1.1 6L2.8 -1H.6Z', '#050610')
const home = (c) => path('M-11 -1L0 -11L11 -1H8V9H2.6V2H-2.6V9H-8V-1Z', c)
const turnIcon = (c) => path('M9 9V-2A8 8 0 0 0 -7 -2V8M-13 2L-7 8L-1 2', 'none', c, 3.6)
const flag = (c) => path('M-7 10V-10H2L4 -7H10V3H1L-1 0H-7Z', c, 'none') + rect(-8, -10, 3, 21, 1.5, c)
const clock = (t) => two(floor(t / 3600) % 24) + ':' + two(floor(t / 60) % 60)
function gauge(x, y, n, progress, icon, c, accent, muted, ticked = true) {
  let d = ''
  if (ticked) {
    d += seq(31, (i) =>
      line(
        pos(222 + i * 9.2, i % 5 === 0 ? 27 : 30),
        pos(222 + i * 9.2, 34),
        i / 30 <= progress ? accent : muted,
        2.9,
      ),
    )
  } else {
    d += arc(32, 222, 498, muted, 5) + arc(32, 222, 222 + 276 * progress, accent, 5)
  }
  const a = 222 + 276 * progress
  d += circle(...pos(a, 32), 6.8, 'black') + circle(...pos(a, 32), 4.8, accent)
  return move(
    x,
    y,
    move(-240, -240, d) + label(n, 0, -2, 19.5, c, -8, 'index', 42) + move(0, 28, icon(accent)),
  )
}
// Times are unwrapped seconds. A symmetric trip lasts at most one hour.
// An early turnaround can shorten the return leg.
const walk = { start: 34140, by: 36900, turned: 35520 }
function trip(time, { start, by, turned = (start + by) / 2 } = walk) {
  if (by <= start || by - start > 3600 || turned < start || turned > (start + by) / 2)
    throw Error('Use a positive round trip of at most 60 minutes and turn by its midpoint.')
  const back = time >= turned
  const eta = 2 * min(turned, max(time, start)) - start
  const remaining = max(0, eta - time)
  const half = remaining / 20
  const offset = -(time + remaining / 2) / 10
  return {
    time,
    eta,
    now: -half,
    end: half,
    offset,
    goal: by / 10 + offset,
    back,
    countdown: Math.ceil(back ? remaining : (start + by) / 2 - time),
    arrived: time >= 2 * turned - start,
  }
}
const nav = (c) => path('M0 -11L10 10L0 6L-10 10Z', c)
const check = (c) => path('M-9 0L-3 6L9 -7', 'none', c, 3.7)
function frame({
  time = 35340,
  theme = 0,
  ambient = 0,
  plan = walk,
  signal = 0,
  heartRate = 72,
  charge = 84,
  fast = false,
} = {}) {
  const [paper, cold, purple, mid, dim] = palettes[theme]
  const ink = mix(paper, mid, ambient * 0.5),
    ice = mix(cold, mid, ambient * 0.45),
    lilac = mix(purple, mid, ambient * 0.35)
  const hot = 1 - ambient
  if (ambient === 1) time = floor(time / 60) * 60
  const { now, end, goal, offset, eta, countdown, back, arrived } = trip(time, plan)
  let s = ''
  // The outer ring reads minutes before the deadline. The inner
  // chapter shows the wall-clock minute. They share the same minute pitch.
  for (let i = 0; i < 60; i++) {
    const a = i * 6 + offset
    if (hot > 0 && i > 1 && i < 59) {
      const theta = goal - i * 6
      const [x, y] = pos(theta, 218)
      const rotation = gap(theta, 0) < 90 ? wrap(theta + 180, 360) - 180 : wrap(theta, 360) - 180
      const printed =
        i % 2 ? '' : rot(rotation, x, y, label(two(i), x, y, 11.7, mix(ink, mid, 0.4), -42, 'code'))
      s += alpha(
        hot,
        i % 2 ? circle(x, y, 2.1, mid) : alpha(0.4 + 0.6 * ramp(abs(rotation), 90, 86), printed),
      )
    }
    s +=
      i % 5 === 0
        ? label(two(i), ...pos(a, 187), 15.5, ink, -18, 'index')
        : line(
            pos(a, 183 + ambient * 2),
            pos(a, 192 - ambient),
            mix(mid, dim, 0.4 * ambient),
            4.2 - 1.8 * ambient,
          )
  }
  for (let i = 0; i < 120; i++) {
    const a = i * 3 + offset
    s += alpha(
      i % 2 ? hot : 1,
      line(
        pos(a, i % 10 === 0 ? 155 : i % 2 ? 163 : 160),
        pos(a, 168),
        i % 10 === 0 ? ice : i % 2 ? dim : mid,
        i % 10 === 0 ? 3.8 - ambient : 2.5 - 0.7 * ambient,
      ),
    )
  }
  s += ring(240, 240, 145, dim, 2.8 - ambient) + arc(145, now, end, ice, 5 - 2 * ambient)
  if (goal - end > 0.08) s += arc(145, end, min(goal, end + 359.999), lilac, 5 - 2 * ambient)
  s +=
    alpha(hot, circle(...pos(goal, 217), 14, lilac)) +
    move(...pos(goal, 217), scale(0.78, 0.78, flag(mix('#121327', lilac, ambient))))
  const needle = (angle, c, w, open) => {
    let l = line([240, 240], pos(angle, 129), c, w)
    if (open) l += line([240, 240], pos(angle, 129), '#000000', w - 7 + 2 * ambient)
    return l + circle(...pos(angle, 145), 10, 'black') + circle(...pos(angle, 145), 7 - ambient, c)
  }
  s += needle(end, lilac, 17, true) + needle(now, ice, 8 - 3 * ambient, false)
  s += circle(240, 240, 14, 'black') + ring(240, 240, 9, ice, 4 - ambient)
  const icon = arrived ? check : back && !signal ? nav : turnIcon
  const title = arrived
    ? 'HOME'
    : signal > 0.5
      ? 'TURN'
      : fast
        ? Math.ceil(countdown / 60) + ' MIN'
        : two(floor(countdown / 60)) + ':' + two(countdown % 60)
  const dimTitle = arrived ? 'HOME' : Math.ceil(countdown / 60) + ' MIN'
  const fill = mix(lilac, ice, signal),
    dark = mix('#111328', lilac, ambient)
  const badge = (x, y, w, h, d) =>
    move(
      x,
      y,
      alpha(hot, rect(-w / 2, -h / 2, w, h, h / 2, fill)) +
        alpha(
          ambient,
          rect(-w / 2, -h / 2, w, h, h / 2, lilac) +
            rect(2 - w / 2, 2 - h / 2, w - 4, h - 4, h / 2 - 2, 'black'),
        ) +
        d,
    )
  const compact = fast ? 1 - ramp(end, 51.8, 53.8) : end < 53 ? 1 : 0
  if (compact < 1) {
    const top = badge(
      240,
      144,
      132,
      36,
      move(-43, 0, icon(dark)) +
        alpha(hot, label(title, 15, 0, 20, dark, -42, 'code', 77)) +
        alpha(ambient, label(dimTitle, 15, 0, 17, dark, -42, 'code', 73)),
    )
    const etaRow = move(
      240,
      185,
      move(-38, 0, home(lilac)) + label(clock(eta), 13, 0, 18.5, ink, -22, 'index'),
    )
    s += alpha(1 - compact, top + etaRow)
  }
  if (compact > 0) {
    const x = 73 + end * 0.17,
      y = 174 + end * 0.9
    const left = move(
      240 - x,
      y,
      move(0, -17, scale(0.89, 0.89, icon(lilac))) +
        alpha(hot, label(title, 0, 9, 16.5, lilac, -68, 'code', 63)) +
        alpha(ambient, label(dimTitle, 0, 9, 15.5, lilac, -68, 'code', 63)),
    )
    const right = move(
      240 + x,
      y,
      move(0, -17, home(lilac)) + label(clock(eta), 0, 9, 17.6, ink, -22, 'index', 60),
    )
    s += alpha(compact, left + right)
  }
  function reading(x, num, f, shape, c, steps) {
    const k = 0.925 - 0.103 * ramp(end, 70, 89)
    return move(
      x,
      274 + 9 * ramp(end, 70, 89) + 8 * ramp(end, 38, 51) * (1 - ramp(end, 54, 61)),
      alpha(hot, scale(k, k, gauge(0, 0, String(num), sat(f), shape, ink, c, dim, steps))) +
        alpha(ambient, move(0, -12, shape(c)) + label(String(num), 0, 12, 17, ink, 0, 'small')),
    )
  }
  s +=
    reading(154, heartRate, (heartRate - 40) / 110, heart, lilac, true) +
    reading(326, charge, charge / 100, battery, ice, false)
  s += label(clock(time), 240, 331, 38, mix(paper, cold, 0.65 * ambient), -31, 'lens', 142)
  return s
}
// The first few seconds show the decision in real time. Compress the
// approach to the deadline, hold at the turn, then play the trip home.
function story(t) {
  const out = ramp(t, 2, 5.8)
  const homeward = ramp(t, 7.55, 13.65)
  const time = t < 2 ? 35340 + max(0, t - 1) : t < 5.8 ? 35341 + out * 179 : 35520 + homeward * 1380
  const signal = t >= 5.8 && t < 7.55 ? 0.79 + 0.21 * cos(2 * PI * (t - 5.8)) : 0
  return { time, ambient: 1 - ramp(t, 0.36, 1) + ramp(t, 13.91, 14.7), signal, fast: t > 7.55 }
}
function svg(opt, n = 480) {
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
    size = 1296,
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
    'Turnpoint.mp4',
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  sharp.concurrency(1)
  const render = (t) =>
    sharp(Buffer.from(svg(t, size)))
      .ensureAlpha()
      .raw()
      .toBuffer()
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
    return still(t, 'Turnpoint-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Ivory: { theme: 1 },
    Mono: { theme: 2 },
    'Mono-AOD': { theme: 2, ambient: 1 },
    'Ivory-AOD': { theme: 1, ambient: 1 },
    Turn: { time: 35520, signal: 1 },
    Return: { time: 36000 },
    Home: { time: 36900 },
  })) {
    await still(options, 'Turnpoint-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Turnpoint-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, trip, walk }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
