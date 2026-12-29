// Crosslight. Original clock study on a 480-unit circular canvas.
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

// Drawn monoline numerals. All dimensions are in a 53 x 100 cell.
const glyphs = [
  'M0 29C0 9 11 0 26.5 0S53 9 53 29V71C53 91 42 100 26.5 100S0 91 0 71Z',
  'M0 20L25 1V100',
  'M0 26C0 10 10.5 0 26 0C42 0 52 10 52 25C52 36 48 43 38 54L0 98.5H54',
  'M0 1.5H50L17 44H23C43 44 53 55 53 72C53 89 42 100 25 100C12 100 4 95 0 83',
  'M42 100V1H39L0 73H58',
  'M50 1.5H5L2 48C8 42 15 39 25 39C43 39 53 50 53 69C53 89 42 100 25 100C11 100 3 93 0 83',
  'M44 0L6 57C-7 78 4 100 26 100C42 100 53 88 53 72C53 55 42 44 27 44C19 44 12 48 7 55',
  'M0 1.5H54L16 100',
  'M26.5 46C12 46 2 37 2 23S12 0 26.5 0S51 9 51 23S41 46 26.5 46ZM26.5 46C11 46 0 57 0 73S11 100 26.5 100S53 89 53 73S42 46 26.5 46Z',
  'M9 100L47 43C60 22 49 0 27 0C11 0 0 12 0 28C0 45 11 56 26 56C34 56 41 52 46 45',
]
const sizes = [53, 25, 54, 53, 58, 53, 53, 54, 53, 53]
function clock(h, m, color, w) {
  const digits = [...(two(h) + two(m))].map(Number)
  const width = digits.reduce((a, b) => a + sizes[b], 0) + 2 * 22 + 48
  let x = -width / 2,
    out = ''
  for (let i = 0; i < 4; i++) {
    const n = digits[i]
    out += move(x, 0, path(glyphs[n], 'none', color, w, 'butt'))
    x += sizes[n]
    if (i === 1) {
      out += circle(x + 24, 30, w * 0.78, color) + circle(x + 24, 76, w * 0.78, color)
      x += 48
    } else x += 22
  }
  return move(240, 130, scale(1.085, 1.1, out))
}
const themes = [
  ['#09314C', '#017886', '#54D7C4', '#FFD49A', '#EB4F78', '#871546', '#3F123B', '#F96C47', '#250F34'],
  ['#151439', '#323573', '#B6608F', '#FFB55B', '#F8515A', '#882C60', '#3A2257', '#F68B37', '#0D1632'],
  ['#0B1422', '#1A2A3B', '#336470', '#C5FDE9', '#358AA0', '#204367', '#0D233C', '#72DDCF', '#08121F'],
]
const url = (id) => 'url(#' + id + ')'
function stops(st) {
  return st
    .map(([k, c, a = 1]) => '<stop offset="' + k + '" stop-color="' + c + '" stop-opacity="' + a + '"/>')
    .join('')
}
function lin(id, x, y, X, Y, st) {
  return (
    '<linearGradient id="' +
    id +
    '" gradientUnits="userSpaceOnUse" x1="' +
    x +
    '" y1="' +
    y +
    '" x2="' +
    X +
    '" y2="' +
    Y +
    '">' +
    stops(st) +
    '</linearGradient>'
  )
}
function glow(id, x, y, r, st) {
  return (
    '<radialGradient id="' +
    id +
    '" gradientUnits="userSpaceOnUse" cx="' +
    x +
    '" cy="' +
    y +
    '" r="' +
    r +
    '">' +
    stops(st) +
    '</radialGradient>'
  )
}
const white = '#FFFFFF',
  black = '#000000'
const box = path('M-1 -1H481V481H-1Z', 'PLACE')
function sheet(id) {
  return box.replace('PLACE', url(id))
}
function glass(x, y, p) {
  const [night, sea, haze, sun, rose, wine, deep, flame, base] = p
  const a = min(0.71, 94 / (x - 60)),
    b = min(0.66, 88 / (420 - x))
  let defs =
    lin('sky', 208, 1, 264, 372, [
      [0, night],
      [0.53, sea],
      [0.95, haze],
      [1, sun],
    ]) +
    glow('day', x, y, 125, [
      [0, '#FFFFDD'],
      [0.2, sun, 0.98],
      [0.58, sun, 0.24],
      [1, sun, 0],
    ]) +
    lin('left', x, y, 3, 300, [
      [0, sun],
      [0.34, flame],
      [0.72, rose],
      [1, wine],
    ]) +
    lin('right', x, y, 485, 326, [
      [0, sun],
      [0.35, rose],
      [0.76, wine],
      [1, deep],
    ]) +
    lin('depth', x, y, x - 30, 476, [
      [0, flame],
      [0.33, wine],
      [1, base],
    ]) +
    lin('north', 458, 28, 120, 255, [
      [0, '#249FB0', 0.52],
      [1, night, 0],
    ]) +
    glow('wash', 455, 108, 260, [
      [0, mix(haze, sea, 0.32), 0.55],
      [1, sea, 0],
    ]) +
    lin('fold', x - 42, y + 51, x + 24, y - 54, [
      [0, night, 0.25],
      [0.48, night, 0.025],
      [0.52, white, 0.23],
      [1, white, 0.01],
    ]) +
    glow('aqua', 445, 76, 290, [
      [0, '#03C9DD', 0.48],
      [1, sea, 0],
    ]) +
    glow('indigo', 27, 272, 250, [
      [0, '#3A1166', 0.8],
      [1, '#541764', 0],
    ]) +
    glow('shade', 260, 90, 350, [
      [0, night, 0.08],
      [0.5, night, 0.105],
      [1, night, 0.35],
    ]) +
    glow('shine', x, y, 92, [
      [0, white],
      [0.06, '#FFEAC1', 0.92],
      [0.24, sun, 0.38],
      [1, sun, 0],
    ]) +
    glow('edge', x, y, 228, [
      [0, white],
      [0.34, '#FFFACD', 0.62],
      [1, white, 0],
    ])
  const A = [-2, y - a * (x + 2)],
    B = [482, y - b * (482 - x)],
    C = [482, y + a * (482 - x)],
    D = [-2, y + b * (x + 2)],
    O = [x, y]
  const poly = (pts, c, t = 1) => alpha(t, path('M' + pts.join('L') + 'Z', c))
  let s = sheet('sky') + sheet('aqua') + sheet('wash') + sheet('indigo') + sheet('day')
  s += poly(
    [
      [0, 30],
      [0, 105],
      [482, 394.2],
      [482, 319.2],
    ],
    white,
    0.051,
  )
  s += poly(
    [
      [480, 0],
      [480, 116],
      [0, 375],
      [0, 259],
    ],
    url('north'),
  )
  s += poly(
    [
      [0, 0],
      [0, 144],
      [265, 0],
    ],
    night,
    0.13,
  )
  s += poly(
    [
      [480, 80],
      [480, 178],
      [0, 437],
      [0, 339],
    ],
    white,
    0.058,
  )
  s += poly(
    [
      [0, 118],
      [0, 202],
      [480, 490],
      [480, 406],
    ],
    night,
    0.11,
  )
  s += poly(
    [
      [0, 199],
      [0, 275],
      [480, 15],
      [480, -61],
    ],
    night,
    0.082,
  )
  s += sheet('shade')
  s += poly([A, O, D], url('left')) + poly([B, O, C], url('right'))
  s += poly([O, C, [482, 482], [-2, 482], D], url('depth'))
  s += poly([[-2, A[1] + 88], O, [-2, A[1] + 184]], '#FEEAB5', 0.14)
  s += poly([[-2, A[1] + 108], [x - 95, y + 95 * b], D], deep, 0.15)
  s += poly([B, [482, B[1] + 77], O], rose, 0.39)
  s += poly([[482, B[1] + 77], [482, B[1] + 161], O], deep, 0.22)
  s += poly([O, [x + 138 / a, 488], [x - 12, 488], [x - 117, y + b * 117]], base, 0.28)
  s += poly([O, [x - 152 / b, 502], [x - 58, 502], [x + 80, y + a * 80]], sun, 0.15)
  s += poly([D, [x - 125, y + b * 125], [x - 15, 483], [-2, 483]], base, 0.22)
  s += line(A, C, url('edge'), 1.15) + line(B, D, url('edge'), 1.15)
  s += sheet('shine') + alpha(0.16, sheet('fold'))
  s += poly([O, [x + 80, y + a * 80], [x - 5, y + 80 * a + 85 * b], [x - 85, y + b * 85]], sun, 0.1)
  s += poly([O, [x + 80, y - 80 * b], [x - 1, y - 80 * b - 81 * a], [x - 81, y - 81 * a]], white, 0.1)
  return '<defs>' + defs + '</defs>' + s
}
function frame({ time = 10 * 3600 + 8 * 60 + 30, ambient = 0, theme = 0, date = 'MON, DEC 28' } = {}) {
  const m = floor(time / 60) % 60,
    h = floor(time / 3600) % 24
  const u = wrap(time, 120) / 60
  const x = 240 + (1 - abs(u - 1) - 0.5) * 144 * (1 - ambient),
    y = 350
  const p = themes[theme]
  let s = ambient === 1 ? '' : alpha(1 - ambient, glass(x, y, p))
  s += alpha(
    ambient,
    '<defs>' +
      glow('ghost', 240, 350, 132, [
        [0, p[3]],
        [0.5, p[4], 0.69],
        [1, p[4], 0],
      ]) +
      glow('pin', 240, 350, 18, [
        [0, p[3], 0.65],
        [0.22, p[3], 0.16],
        [1, p[3], 0],
      ]) +
      '</defs>' +
      sheet('pin') +
      path('M90 269.75L390 430.25M90 423.5L390 276.5', 'none', url('ghost'), 2.1),
  )
  s += clock(h, m, mix(white, '#D1DEE0', ambient), 6 - ambient * 1.5)
  s += label(date, 240, 85, 16.3, mix(white, '#9FAFB5', ambient), 180)
  return s
}
function svg(opt = {}, n = 480) {
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" width="' +
    n +
    '" height="' +
    n +
    '" viewBox="0 0 480 480"><defs><clipPath id="dialclip">' +
    circle(240, 240, 240, white) +
    '</clipPath></defs><g clip-path="url(#dialclip)">' +
    circle(240, 240, 241, black) +
    frame(opt) +
    '</g></svg>'
  )
}
// Demo compresses a two-minute cycle into twelve seconds.
function story(t) {
  const active = ramp(t, 0.35, 1.45) - ramp(t, 13.55, 14.65)
  return { time: 10 * 3600 + 8 * 60 + 30 + 120 * sat((t - 1.5) / 12), ambient: 1 - active }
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
  const fps = 30,
    frames = 15 * fps,
    size = 1080,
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
    'Crosslight.mp4',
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
    return still(story(t), 'Crosslight-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Ember: { theme: 1 },
    Glacier: { theme: 2 },
    'Glacier-AOD': { theme: 2, ambient: 1 },
    'Ember-AOD': { theme: 1, ambient: 1 },
  })) {
    await still(options, 'Crosslight-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Crosslight-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, clock, svg, story }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
