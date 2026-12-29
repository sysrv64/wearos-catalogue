// Passage. Independent motion study, 480 logical units.
const sharp = require('sharp')
const fs = require('node:fs')
const { sin, cos, PI, floor, max, min, round, abs, sqrt } = Math
const letters = require('./letters.json')
const sat = (t) => max(0, min(t, 1))
const smooth = (t) => sat(t) ** 2 * (3 - 2 * sat(t))
const ramp = (t, a, b) => smooth((t - a) / (b - a))
const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('')
const group = (x, d) => '<g transform="' + x + '">' + d + '</g>'
const alpha = (t, d) => (t <= 0 ? '' : t >= 1 ? d : '<g opacity="' + sat(t) + '">' + d + '</g>')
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
const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))
const mix = (a, b, t) =>
  '#' +
  rgb(a)
    .map((x, i) =>
      round(x + (rgb(b)[i] - x) * sat(t))
        .toString(16)
        .padStart(2, '0'),
    )
    .join('')
function label(str, x, y, h, c, track = 0, face = 'medium', limit = 500, outline = 0) {
  const raw = letters[face],
    items = Array.from(str, (ch) => raw[ch])
  let x0 = items[0][1][0],
    end = items.at(-1),
    w = items.reduce((a, v) => a + v[2] + track, 0) - track - end[2] + end[1][2] - x0
  let k = min(h / raw.H[1][3], limit / w),
    dx = -x0
  return move(
    x - (w * k) / 2,
    y + 358 * k,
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
const rail = (c, bg) =>
  rect(-14, -17, 28, 29, 6, c) +
  rect(-10, -10, 20, 10, 2, bg) +
  rect(-4.8, -14.4, 9.6, 1.9, 1, bg) +
  seq(2, (i) => circle(i * 15 - 7.5, 6, 2.5, bg)) +
  path('M-7 11L-13 17H-8L-6 15H6L8 17H13L7 11Z', c)
const palettes = [
  ['#F3F6E9', '#D6ED89', '#AECAB7', '#38463C'],
  ['#F2F3FA', '#B7D8FF', '#D3BFF5', '#333E50'],
]
const home = (c) => path('M-16 -3L0 -17L16 -3H12V12H3.5V3H-3.5V12H-12V-3Z', c)

// Sketch a two-link leg from the foot target back to the hip.
// The stance foot travels backwards and the swing foot clears the ground.
function walker(c, phase) {
  const stride = cos(phase),
    lift = sin(phase),
    bob = 1.6 * lift * lift
  const hip = [-1, 2 - bob],
    shoulder = [1, -8 - bob]
  function leg(side) {
    const foot = [-1 + side * stride * 9, 17 - max(0, side * lift) * 6]
    const dx = foot[0] - hip[0],
      dy = foot[1] - hip[1],
      d = Math.hypot(dx, dy)
    const k = sqrt(max(0, 9 * 9 - (d * d) / 4)) / d
    const knee = [hip[0] + dx / 2 + k * dy, hip[1] + dy / 2 - k * dx]
    return path('M' + hip + 'L' + knee + 'L' + foot, 'none', c, 4.6)
  }
  function arm(side) {
    const a = side * stride
    return path(
      'M' + shoulder + 'l' + [7 * a - 1, 6 - 3 * a * a] + 'l' + [4 + 3 * a, 5 - 3 * a],
      'none',
      c,
      3.9,
    )
  }
  return (
    leg(-1) +
    leg(1) +
    arm(-1) +
    arm(1) +
    path('M' + hip + 'L' + shoulder, 'none', c, 7) +
    circle(3, -16 - bob, 4.2, c)
  )
}

// The route is parametrised by distance, including the quarter circles.
const bend = 25 * PI,
  half = 109 + bend + 8
function route(u) {
  const d = abs(u) * half,
    dir = u < 0 ? -1 : 1,
    angle = min(PI / 2, max(0, (d - 109) / 50))
  const x = min(109, d) + 50 * sin(angle),
    y = 50 * (1 - cos(angle)) + max(0, d - 109 - bend)
  return [240 + dir * x, 240 + dir * y]
}
const left = 'M81 182V190A50 50 0 0 0 131 240H240'
const right = 'M240 240H349A50 50 0 0 1 399 290V298'
const two = (n) => String(n).padStart(2, '0')
function clock(m) {
  const h = ((floor(m) % 1440) + 1440) % 1440
  return [two(floor(h / 60)), two(h % 60)]
}
const trip = { train: 10 * 60 + 23, walk: 8, lead: 12 }
const lerp = (a, b, t) => a + (b - a) * t

// Each number keeps its native proportions. Reposition a shared digit
// instead of crossfading two entire lines of type on the minute.
function pair(before, after, x, y, c, amount, ambient) {
  function metrics(str) {
    const [a, b] = Array.from(str, (ch) => letters.regular[ch])
    const gap = a[2] - a[1][2] + b[1][0] - 9,
      wa = a[1][2] - a[1][0],
      wb = b[1][2] - b[1][0]
    const w = wa + wb + gap,
      k = min(134 / 716, 216 / w)
    return [x - (k * (wb + gap)) / 2, x + (k * (wa + gap)) / 2, k * 716]
  }
  const a = metrics(before),
    b = metrics(after)
  const h = lerp(a[2], b[2], amount)
  return seq(2, (i) => {
    const center = lerp(a[i], b[i], amount)
    function one(ch, dy) {
      const write = (w) => label(ch, center, y + dy, h, c, 0, 'regular', 500, w)
      return alpha(1 - ambient, write(0)) + alpha(ambient, write(2.6))
    }
    if (before[i] === after[i]) return one(after[i], 0)
    return (
      alpha(1 - amount, one(before[i], -amount * 12)) + alpha(amount, one(after[i], (1 - amount) * 12))
    )
  })
}

function frame(opt = {}) {
  const {
    now = 609,
    ambient = 0,
    theme = 0,
    train,
    walk,
    lead,
    change = 1,
    rest = 0,
    beat = 0,
  } = Object.assign({}, trip, opt)
  const [paper, key, railColor, muted] = palettes[theme]
  const ink = mix(paper, '#B7BDB6', ambient),
    lime = mix(key, '#A9B697', ambient),
    mint = mix(railColor, '#82958D', ambient)
  const go = train - walk,
    walking = sat((now - go) / walk),
    before = sat((go - now) / lead)
  const takeoff = ramp(now, go, go + 0.28),
    arrival = ramp(walking, 0.855, 1)
  const [hh, mm] = clock(now),
    [oldH, oldM] = clock(now - 1)
  const offset = 24 * (1 - rest)
  let s = pair(oldH, hh, 240 + offset, 137 + rest * 16, ink, change, ambient)
  s += pair(oldM, mm, 240 - offset, 343 - rest * 16, lime, change, ambient)
  if (rest === 1) return s
  const dark = '#091106',
    goTime = now >= go && now < go + 0.28
  const signal = goTime ? beat : 0
  const bar = 6 - ambient * 3.6
  // The clock cursor is absorbed by the walking badge at the changeover.
  let r =
    path(left, 'none', mix(lime, mix(muted, lime, 0.23), ramp(now, go - 0.08, go)), bar) +
    path(right, 'none', mix(mint, lime, takeoff), bar)
  if (before > 0) {
    const offset = lerp(30 / half, 1 - 40 / half, before)
    const [x, y] = route(-offset)
    const dist = half * (1 - offset)
    r +=
      '<g stroke-dasharray="' +
      dist +
      ' 500">' +
      path(left, 'none', mix(muted, lime, 0.23), bar) +
      '</g>'
    r += alpha(
      ramp(before, 0, 0.063) * (1 - ambient),
      circle(x, y, 13, 'black') + circle(x, y, 8.7, ink),
    )
  }
  // A hollow node preserves the leave-by position once the walker moves.
  r += alpha(takeoff, circle(240, 240, 9, lime) + circle(240, 240, 4, 'black'))
  const hc = mix(lime, mint, takeoff),
    tc = mix(mint, lime, arrival)
  function badge(x, y, r, c, icon) {
    return move(
      x,
      y,
      alpha(1 - ambient, circle(0, 0, r, c) + icon(dark, c)) + alpha(ambient, icon(c, 'black')),
    )
  }
  r += badge(81, 182, 32, hc, home)
  const leftLabel = now < go ? Math.ceil(go - now) + ' min' : goTime ? 'Now' : clock(go).join(':')
  r += label(leftLabel, 100, 126, 20, hc, 0, 'medium', 76)

  r += label(clock(train).join(':'), 380, 354, 20, tc, 0, 'medium', 76)
  const [x, y] = route(0.68 * walking + 0.24 * arrival)
  const radius = 25 + 3.5 * signal
  const pose = ambient ? 0 : walking * PI * 12
  const shrink = 1 - arrival
  if (shrink > 0)
    r += move(
      x,
      y,
      scale(
        shrink,
        shrink,
        circle(0, 0, radius + 5, 'black') +
          badge(0, 0, radius, lime, (c) => scale(0.83, 0.83, walker(c, pose))),
      ),
    )
  r += badge(399, 298, 32 + 3 * arrival * beat, tc, rail)
  return s + alpha(1 - rest, r)
}

// Accelerated storyboard in seconds. Hold at the two decisions.
function story(t) {
  const now = 609 + 6 * sat((t - 1.9) / 4.2) + 8 * sat((t - 7.55) / 5.2)
  const beat = sin(PI * t * 1.42) ** 2
  const ambient = 1 - ramp(t, 0.3, 0.93) + ramp(t, 13.86, 14.55)
  const rest = ramp(t, 13.12, 13.85)
  const change =
    now < 610
      ? 1
      : now >= 615 && now < 616
        ? ramp(t, 6.1, 6.25)
        : now === 623
          ? ramp(t, 12.75, 12.9)
          : ramp(now % 1, 0, 0.19)
  return { now, beat, ambient, change, rest }
}
function svg(opt, n) {
  if (typeof opt === 'number') opt = story(opt)
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    n +
    '" height="' +
    n +
    '" viewBox="0 0 480 480">' +
    circle(240, 240, 240, '#000000') +
    frame(opt) +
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
    'Passage.mp4',
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  sharp.concurrency(1)
  for (let i = 0; i < frames; i += chunk) {
    const batch = await Promise.all(
      Array.from({ length: Math.min(chunk, frames - i) }, (_, j) =>
        sharp(Buffer.from(svg((i + j) / fps, size)))
          .ensureAlpha()
          .raw()
          .toBuffer(),
      ),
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
    return still(t, 'Passage-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Iris: { theme: 1 },
    Leave: { now: 615 },
    Walk: { now: 619.6 },
  })) {
    await still(options, 'Passage-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Passage-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, clock, route }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
