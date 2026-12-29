// Perch. A small bird and two hands, 480 logical units.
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
const rgb = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))
function label(str, x, y, h, c, track = 0, face = 'regular', limit = 500, outline = 0) {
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
const wrap = (x, n) => ((x % n) + n) % n
const two = (n) => String(wrap(n, 60)).padStart(2, '0')
const palettes = [
  ['#F4F1DB', '#C2DFA1', '#7FA990', '#FFCE7B', '#D87D4B'],
  ['#E2EEEF', '#9CCADD', '#779DB3', '#FFF1CC', '#B69477'],
  ['#F4E7D8', '#ECAB86', '#BC7767', '#FDE8BB', '#D49162'],
]
const lerp = (a, b, t) => a + (b - a) * t
const points = (a, r) => [sin(rad(a)) * r, -cos(rad(a)) * r]
const angleGap = (a, b) => abs(wrap(a - b + 180, 360) - 180)
function bird(colors, flight = 0, wing = 0, blink = 0, nod = 0) {
  const [ivory, pale, sage, gold, rust] = colors
  const legs = path('M-6 -13L-6 -2M5 -13L5 -2', 'none', rust, 3.4)
  const tail = path('M-16 -27L-42 -34Q-45 -35 -43 -31L-26 -13L-14 -14Z', rust)
  const body = path(
    'M-30 -28C-14 -26 -11 -31 -5 -40C3 -54 23 -50 25 -36C28 -21 17 -7 1 -7C-17 -7 -24 -19 -30 -28Z',
    gold,
  )
  const bill = path('M24 -38L34 -34Q35 -33 34 -33L24 -30Z', ivory)
  const eye =
    blink > 0.8 ? path('M12 -36Q15 -34 18 -36', 'none', '#192219', 1.8) : circle(15, -37, 2.6, '#142015')
  const feather = path('M5 -24C0 -32 -17 -26 -32 -28C-28 -14 -4 -8 5 -24Z', rust)
  return (
    alpha(1 - flight, legs) +
    rot(nod, 0, -9, rot(5 * flight, -16, -24, tail) + body + bill + eye + rot(wing, 3, -24, feather))
  )
}
const memo = new Map()
const plus = (a, b) => [a[0] + b[0], a[1] + b[1]]
const mul = (p, f) => [p[0] * f, p[1] * f]
const rotate = (p, a) => [
  p[0] * cos(rad(a)) - p[1] * sin(rad(a)),
  p[0] * sin(rad(a)) + p[1] * cos(rad(a)),
]
const length = (p) => Math.hypot(...p)
function layout(t) {
  const ma = wrap(t / 10, 360),
    ha = wrap(t / 120, 360)
  const side = ma < 180 ? 1 : -1,
    tilt = ma < 180 ? ma - 90 : ma - 270
  return { ma, ha, side, tilt }
}
function pose(t, progress, plan) {
  const { ma, ha, side, tilt } = layout(t)
  if (!plan.side) {
    const p = points(ma, 71 + 51 * progress)
    return { foot: p, angle: tilt, face: side, start: p, end: p, twig: false }
  }
  const angle = plan.side * plan.tilt
  const start = points(ma, plan.root)
  const axis = rotate([plan.side, 0], angle)
  const foot = plus(start, mul(axis, plan.first + plan.run * progress))
  const end = plus(start, mul(axis, plan.first + plan.run + 11))
  return { foot, angle, face: plan.side, start, end, twig: true }
}
// The leaf is enclosed by four discs for perch clearance checks.
const upright = (angle, face) => max(-14, min(18, -angle * face * 0.51))
function clear(t, progress, plan) {
  const { foot, angle, face, start, end, twig } = pose(t, progress, plan)
  const { ma, ha } = layout(t)
  const samples = [
    [-24, -23, 12],
    [0, -24, 22],
    [12, -35, 17],
    [-40, -31, 6],
    [32, -34, 5],
  ]
  const tip = rotate(end, -ma)
  if (twig && (length(end) > 164 || abs(tip[0]) < 38)) return false
  for (const [x, y, r] of samples) {
    const center = plus(rotate([x, y + 9], upright(angle, face)), [0, -9])
    const P = plus(foot, rotate([center[0] * face, center[1]], angle)),
      a = rotate(P, -ma),
      b = rotate(P, -ha)
    if (length(P) > 182 - r || length(P) < r + 14) return false
    if (twig && Math.hypot(a[0], a[1] + min(173, max(0, -a[1]))) < r + 6) return false
    for (const [y0, r0] of [
      [42, 30],
      [75, 34],
      [107, 24],
      [127, 10],
    ]) {
      if (Math.hypot(b[0], b[1] + y0) < r + r0 + 3) return false
    }
  }
  if (twig) {
    for (const f of [0.25, 0.5, 0.75, 1]) {
      const [x, y] = rotate(plus(mul(start, 1 - f), mul(end, f)), -ha)
      if (y < 0 && Math.hypot(x, y + min(117, max(30, -y))) < 28 && angleGap(ma, ha) > 18) return false
    }
  }
  return true
}
function choose(t) {
  const id = wrap(floor(t / 60), 720)
  if (memo.has(id)) return memo.get(id)
  const base = id * 60,
    a = layout(base + 30)
  const candidates = []
  if (abs(a.tilt) <= 39) candidates.push({ side: 0 })
  for (const [root, first, run, tilt] of [
    [60, 51, 36, -9],
    [74, 49, 36, -8],
    [44, 48, 34, -15],
    [48, 61, 33, 5],
    [25, 59, 43, -12],
    [0, 77, 44, -12],
    [0, 77, 44, 10],
    [0, 77, 44, -34],
    [0, 77, 44, 29],
    [0, 87, 34, 0],
    [0, 92, 32, 18],
    [0, 94, 28, 42],
    [0, 94, 28, -48],
  ]) {
    for (const side of [a.side, -a.side]) candidates.push({ root, first, run, side, tilt })
  }
  let plan = candidates.find((p) =>
    [0, 5, 2, 4, 1, 3].every((i) => [0, 9.99].every((dt) => clear(base + i * 10 + dt, i / 5, p))),
  )
  if (!plan) plan = { ...candidates.at(-1), fallback: true }
  memo.set(id, plan)
  return plan
}

// Place a bird at one of six stops. The branch belongs to the whole
// minute so it cannot flip sides in the middle of a hop.
function movement(time, animate, clock = time) {
  const seconds = wrap(clock, 60),
    phase = seconds % 10,
    i = floor(seconds / 10)
  const plan = choose(time)
  const q = animate ? sat(phase / (i === 0 ? 1.24 : 0.49)) : 1
  const arc = 4 * q * (1 - q),
    u = smooth(q)
  const p = pose(time, i === 0 ? 0 : (i - 1 + u) / 5, plan)
  let { foot, angle, face } = p
  let width = 1,
    wing = 0,
    old = null,
    grow = 1
  if (i === 0 && q < 1) {
    const base = floor(time / 60) * 60
    old = pose(base - 0.00001, 1, choose(base - 60))
    const distance = length(plus(old.foot, mul(foot, -1)))
    // Pull long flights towards the dial centre. A short flight still has a lift.
    const height = 22 + min(35, 0.2 * distance)
    const mixFoot = plus(mul(old.foot, 1 - u), mul(foot, u))
    foot = plus(mul(mixFoot, 1 - 0.24 * arc), [0, -height * arc])
    angle = lerp(old.angle, angle, u) * (1 - arc)
    if (face !== old.face) {
      if (q < 0.5) face = old.face
      width = 0.66 + 0.34 * abs(2 * q - 1)
    }
    wing = arc * (31 + 60 * sin(8 * PI * q))
    grow = ramp(q, 0.48, 0.88)
  } else if (q < 1) {
    foot = plus(foot, [0, -11 * arc])
    wing = arc * (16 + 12 * sin(2 * PI * q))
  }
  const blink = animate && abs(phase - 4.14) < 0.085 ? 1 : 0
  const nod = upright(angle, face) + (animate ? 4 * (ramp(phase, 2, 2.25) - ramp(phase, 2.6, 2.92)) : 0)
  return {
    foot,
    angle,
    face,
    width,
    wing,
    blink,
    nod,
    flight: arc,
    old,
    p,
    grow,
    retract: 1 - ramp(q, 0.09, 0.45),
  }
}
function twig(p, grow, c) {
  if (!p?.twig || grow <= 0) return ''
  const a = p.start,
    b = plus(mul(a, 1 - grow), mul(p.end, grow))
  return move(240, 240, line(a, b, c, 3.9))
}
const blade = 'M240 229 C198 199 212 145 240 108 C273 154 285 191 240 229Z'
function frame({ time = 36582, theme = 0, animate = false, ambient = 0 } = {}) {
  const col = palettes[theme],
    [ivory, pale, sage, gold, rust] = col
  const clock = time
  time = lerp(time, floor(time / 60) * 60, ambient)
  const live = 1 - ambient
  const { ha, ma } = layout(time)
  const ink = mix(ivory, '#A6A99D', ambient),
    green = mix(pale, '#A6BA9C', ambient)
  let s = ''
  for (let i = 0; i < 12; i++) {
    if (i % 3 === 0) s += label(String(i || 12), ...pos(30 * i, 204), 30, ink, -12, 'regular')
    else s += circle(...pos(30 * i, 204), lerp(4.8, 2.8, ambient), mix(pale, '#7F9181', ambient))
  }
  const leaf = path(blade, pale) + path('M240 229 Q259 170 240 108C273 154 285 191 240 229Z', sage)
  const ghost =
    path(blade, 'none', green, 3.6) +
    path('M240 229 Q259 170 240 108', 'none', mix(sage, green, 0.25), 2.6)
  s += turn(
    ha,
    line([240, 240], [240, 220], green, lerp(7, 3.6, ambient)) +
      alpha(live, leaf) +
      alpha(ambient, ghost),
  )
  s += line([240, 240], pos(ma, 173), '#000', lerp(12, 9, ambient))
  let songbird = ''
  if (live > 0) {
    const m = movement(time, animate, clock)
    const {
      foot: [x, y],
      angle,
      face,
      width,
      flight,
      wing,
      blink,
      nod,
    } = m
    const bark = mix(ivory, rust, 0.52)
    s += alpha(live, twig(m.old, m.retract, bark) + twig(m.p, m.grow, bark))
    songbird = alpha(
      live,
      move(
        240 + x,
        240 + y,
        rot(angle, 0, 0, scale(face * width, 1, bird(col, flight, wing, blink, nod))),
      ),
    )
  }
  s += line([240, 240], pos(ma, 173), mix(ivory, '#CFD2C6', ambient), lerp(6.4, 4.2, ambient))
  s += circle(240, 240, 11, 'black') + circle(240, 240, lerp(7.5, 5.5, ambient), green)
  return s + songbird
}
// A continuous take. Compress the two rests between hops, preserving
// real-time motion on landing and at the minute boundary.
function story(t) {
  const time = 36578 + t + 7 * ramp(t, 3, 5) + 7 * ramp(t, 6, 8)
  return { time, animate: true, ambient: 1 - ramp(t, 0.32, 1.15) + ramp(t, 13.1, 14.05) }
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
    'Perch.mp4',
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
    return still(t, 'Perch-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Mist: { theme: 1 },
    Maple: { theme: 2 },
    'Maple-AOD': { theme: 2, ambient: 1 },
    'Mist-AOD': { theme: 1, ambient: 1 },
    Twig: { time: 7 * 3600 + 42 },
    Noon: { time: 12 * 3600 + 22 },
  })) {
    await still(options, 'Perch-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Perch-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, choose, pose, clear, layout, movement }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
