// Shear. A kinetic typographic dial in 480 logical units.
const sharp = require('sharp')
const fs = require('node:fs')
const { sin, cos, PI, floor, max, min, round, abs } = Math
const letters = require('./letters.json')
const rad = (a) => (a * PI) / 180
const sat = (t) => max(0, min(t, 1))
const smooth = (t) => sat(t) ** 2 * (3 - 2 * sat(t))
const ramp = (t, a, b) => smooth((t - a) / (b - a))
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
const wrap = (v, n) => ((v % n) + n) % n
const two = (i) => String(wrap(i, 60)).padStart(2, '0')
const palettes = [
  ['#000000', '#F7F4EC', '#FF5028', '#605D5B'],
  ['#EDE9DF', '#191918', '#DE3411', '#ACA89F'],
  ['#000000', '#F1F1EF', '#F1F1EF', '#555556'],
]
const lerp = (x, y, t) => x + (y - x) * t
// Interpolate matching command points, ink bounds and advance widths.
// Curves remain vectors during the whole transition to ambient mode.
function glyph(c, ambient, minute) {
  const [tokens, box, advance] = (minute ? letters.minute : letters.hour)[c]
  const [thin, small, narrow] = letters.fine[c]
  if (minute || ambient === 0) return [tokens.join(' '), box, advance]
  if (ambient === 1) return [thin.join(' '), small, narrow]
  const d = tokens.map((v, i) => (typeof v === 'string' ? v : lerp(v, thin[i], ambient))).join(' ')
  return [d, box.map((v, i) => lerp(v, small[i], ambient)), lerp(advance, narrow, ambient)]
}
function label(str, x, y, color, a, ambient, isMinute = false) {
  const items = Array.from(str, (c) => glyph(c, ambient, isMinute))
  const start = items[0][1][0],
    last = items.at(-1),
    track = isMinute ? -30 : -55
  const width = items.reduce((w, g) => w + g[2] + track, 0) - start - track - last[2] + last[1][2]
  const k = isMinute ? 36 / 1432 : min(195 / 1432, 246 / width)
  let offset = 0
  // At 00 and 30 align the space between glyphs with the minute hand.
  // Otherwise a sliver of the right digit can land on the left of the cut.
  if (!isMinute) {
    const near = 1 - ramp(abs(sin(rad(a))), 0, 0.38)
    if (items.length === 2) {
      const gap = (items[0][1][2] + items[0][2] + track + last[1][0]) / 2 - start
      offset = (width / 2 - gap) * near * k
    } else if (str === '1') offset = 4 * near
  }
  let pen = -start
  return move(
    x + offset - (width * k) / 2,
    y + 716 * k,
    scale(
      k,
      -k,
      items
        .map(([d, _, adv]) => {
          const out = move(pen, 0, path(d, color))
          pen += adv + track
          return out
        })
        .join(''),
    ),
  )
}
function split(draw, a, slit, shift) {
  // Clip in the moving hand's coordinate system and translate parallel to it.
  const piece = (side) =>
    '<clipPath id="cut' +
    side +
    '">' +
    rect(side > 0 ? 240 + slit * 0.5 : -260 - slit * 0.5, -500, 500, 1000, 0, 'white') +
    '</clipPath><g clip-path="url(#cut' +
    side +
    ')">' +
    move(0, shift * side, turn(-a, draw)) +
    '</g>'
  return turn(a, piece(-1) + piece(1))
}
function clock(t) {
  const m = floor(t / 60)
  return { h: String(wrap(floor(m / 60) - 1, 12) + 1), m: wrap(m, 60), sec: wrap(t, 60) }
}
function state({ time = 36589, ambient = 0, theme = 0, animate = false } = {}) {
  const { h, m, sec } = clock(time)
  const before = clock(time - 60)
  const q = animate && ambient < 1 ? ramp(sec, 0, 0.38) : 1
  const a = 6 * (m - 1 + q)
  const [base, ink, red, rail] = palettes[theme]
  const bg = mix(base, '#000000', ambient)
  const paper = mix(ink, '#D2D0CC', ambient)
  const accent = mix(red, theme === 2 ? '#BFBFBD' : '#E35736', ambient)
  return { h, m, sec, before, q, a, bg, paper, accent, rail, ambient }
}
function frame(opt = {}) {
  const { h, m, sec, before, q, a, bg, paper, accent, rail, ambient } = state(opt)
  const jump = q === 1 ? 0 : sin(PI * q)
  const hour = (n) => label(n, 240, 240, paper, a, ambient)
  const art = h === before.h || q === 1 ? hour(h) : alpha(1 - q, hour(before.h)) + alpha(q, hour(h))
  let s = split(art, a, 15 - 2 * ambient, 7 - 6.9 * jump)
  // The swinging tip carries the next minute. Keep both digits upright.
  const tip = (minute, f) => label(two(minute), ...pos(a, 191 + f), paper, a, 0, true)
  s += alpha(1 - q, tip(before.m, 8 * q)) + alpha(q, tip(m, -8 * (1 - q)))
  const tail = -213,
    end = 146
  const cursor = lerp(tail, end, sec / 60)
  const tipColor = mix(rail, accent, ambient)
  s += line(pos(a, tail), pos(a, end), tipColor, 2.6, 'butt')
  if (ambient < 1) {
    const length = lerp(end, cursor, q)
    s += alpha(1 - ambient, line(pos(a, tail), pos(a, length), accent, 3.7, 'butt'))
    s += alpha((1 - ambient) * q, circle(...pos(a, cursor), 5, accent))
  }
  return s
}
function story(t) {
  if (t < 7.55)
    return {
      time: 36595.5 + t,
      ambient: 1 - ramp(t, 0.44, 1.32),
      opacity: 1 - ramp(t, 7.17, 7.55),
      animate: true,
    }
  return {
    time: 28800 + t - 11.2,
    ambient: ramp(t, 13.14, 14.15),
    opacity: ramp(t, 7.55, 7.93),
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
    circle(240, 240, 240, state(opt).bg) +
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
    size = 1350,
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
    'Shear.mp4',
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
    return still(t, 'Shear-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Paper: { theme: 1 },
    Mono: { theme: 2 },
    'Mono-AOD': { theme: 2, ambient: 1 },
    Eight: { time: 8 * 3600 + 38 * 60 + 39 },
    Noon: { time: 43200 },
  })) {
    await still(options, 'Shear-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Shear-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, state, clock }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
