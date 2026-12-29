// Loupe. Independent vector concept. 480 logical units.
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
const cloud = (c, d) =>
  circle(-3, -5, 6.8, d) +
  path('M-7 8A5 5 0 0 1 -7 -2A8 8 0 0 1 8 -1A4.6 4.6 0 0 1 8 8Z', c, 'black', 1.5)
function dialState(time) {
  const seconds = wrap(time, 60),
    minute = floor(time / 60),
    hour = floor(time / 3600)
  return {
    seconds,
    minute: two(minute),
    hour: String(wrap(hour - 1, 12) + 1),
    ma: minute * 6,
    ha: hour * 30,
  }
}
function gauge(x, y, n, progress, icon, c, accent, muted, ticked = true) {
  let d = ''
  if (ticked) {
    d += seq(31, (i) =>
      line(
        pos(222 + i * 9.2, i % 5 === 0 ? 29 : 31),
        pos(222 + i * 9.2, 35),
        i / 30 <= progress ? accent : muted,
        3,
      ),
    )
  } else {
    d += arc(33, 222, 498, muted, 5) + arc(33, 222, 222 + 276 * progress, accent, 5)
  }
  const a = 222 + 276 * progress
  d += circle(...pos(a, 33), 6.8, 'black') + circle(...pos(a, 33), 4.8, accent)
  return move(
    x,
    y,
    move(-240, -240, d) + label(n, 0, -2, 20, c, -9, 'index') + move(0, 28, icon(accent)),
  )
}
// Split the circle at the two hands. Each complication occupies a free
// sector. The wider layouts replace compact badges only where there is room.
function slots(ha, ma) {
  const span = wrap(ma - ha, 360)
  const count = span < 72 ? 0 : span < 144 ? 1 : span <= 216 ? 2 : span <= 288 ? 3 : 4
  const cells = []
  function sector(start, extent, n) {
    for (let i = 0; i < n; i++) {
      const a = start + (extent * (i + 0.5)) / n
      const dh = gap(a, ha),
        dm = gap(a, ma)
      const clearance = min(68 * sin(rad(min(dh, 90))) - 11, 68 * sin(rad(min(dm, 90))) - 7)
      cells.push({ a: wrap(a, 360), size: min(1, clearance / 38), width: extent / n, dh, dm })
    }
  }
  sector(ha, span, count)
  sector(ha + span, 360 - span, 4 - count)
  const cost = (j) => cells.reduce((sum, c, i) => sum + gap(c.a, (i - j) * 90) ** 2, 0)
  let j = 0
  for (let k = 1; k < 4; k++) if (cost(k) < cost(j)) j = k
  return cells.slice(j).concat(cells.slice(0, j))
}

function instruments(ha, ma, colors, old, q, ambient) {
  const [ink, ice, lilac, mid, dim] = colors
  let s = ''
  const cells = slots(ha, ma)
  const prev = slots(old.ha, old.ma)
  cells.forEach(({ a, size, width, dh, dm }, i) => {
    const p = prev[i]
    const drift = wrap(p.a - a + 180, 360) - 180
    a += drift * (1 - q)
    size += (p.size - size) * (1 - q)
    const [x, y] = pos(a, 68)
    const zone = (d) => move(x, y, scale(size, size, d))
    if (ambient > 0) {
      const c = mix(mid, ink, 0.22)
      let badge
      if (i === 1) badge = move(0, -13, battery(mid)) + label('84', 0, 9, 16, c)
      if (i === 3) badge = move(0, -12, heart(mid)) + label('72', 0, 9, 16, c)
      if (i === 0) badge = move(0, -12, cloud(c, mid)) + label('4°', 1, 11, 17, c)
      if (i === 2) badge = label('MON', 0, -13, 13, mid) + label('28', 0, 10, 17, c)
      s += alpha(ambient, zone(badge))
      if (ambient === 1) return
    }
    let live = ''
    if (i === 1 || i === 3) {
      live += zone(
        i === 1
          ? gauge(0, 0, '84', 0.84, battery, ink, ice, dim, false)
          : gauge(0, 0, '72', 0.63, heart, ink, lilac, dim),
      )
    } else if (i === 0) {
      if (dh > 48 && dm > 48 && gap(a, 0) < 12) {
        live += turn(
          a,
          arc(92, -30, 30, dim, 4) +
            arc(92, -30, 6, lilac, 4) +
            circle(...pos(6, 92), 6.8, 'black') +
            circle(...pos(6, 92), 4.6, ice),
        )
        live += label('-2', ...pos(a - 40, 93), 12, lilac) + label('8', ...pos(a + 39, 93), 12, lilac)
        live += move(
          ...pos(a, 62),
          move(-20, 0, scale(1.17, 1.17, cloud(ice, lilac))) + label('4°', 16, 0, 21, ink, 0, 'index'),
        )
      } else {
        live += zone(
          move(0, -18, scale(1.25, 1.25, cloud(ice, lilac))) + label('4°', 2, 11, 20, ink, 0, 'index'),
        )
      }
    } else {
      if (dh >= 68 && dm >= 68 && gap(a, 180) < 14) {
        live += move(
          ...pos(a, 72),
          rect(-51, -18, 102, 36, 18, dim) +
            label('MON', -20, 0, 14, ink, 9) +
            rect(6, -15, 42, 30, 15, lilac) +
            label('28', 27, 0, 15.8, 'black'),
        )
      } else {
        live += zone(
          label('MON', 0, -16, 14, ink, 7) +
            rect(-23, -1, 46, 30, 15, lilac) +
            label('28', 0, 14, 17, 'black'),
        )
      }
    }
    s += alpha(1 - ambient, live)
  })
  return s
}

// Fixed blocks advance in discrete steps. The spring-free ease keeps
// moving apertures clear of the printed scales at the end of each jump.
function frame({ time = 36594, theme = 0, ambient = 0, animate = false } = {}) {
  const colors = palettes[theme]
  const [ink, ice, lilac, mid, dim] = colors
  const now = dialState(time),
    old = dialState(time - 1)
  const { seconds, minute, hour } = now
  const q = animate ? ramp(seconds % 1, 0, 0.36) : 1
  const ma = now.ma - (1 - q) * (now.minute === old.minute ? 0 : 6)
  const ha = now.ha - (1 - q) * (now.hour === old.hour ? 0 : 30)
  const drum = floor(seconds) - 1 + q
  let s = ''
  const active = 1 - ambient
  if (active > 0) {
    let drumInk = ''
    for (let i = 0; i < 60; i++) {
      const a = (i - drum) * 6,
        dist = gap(a, 0)
      if (dist < 7) continue
      const [x, y] = pos(a, 218)
      const v = ramp(dist, 7, 11)
      if (i % 2) drumInk += alpha(v, circle(x, y, 2, mid))
      else {
        const angle = gap(a, 0) <= 87 ? wrap(a + 180, 360) - 180 : wrap(a, 360) - 180
        const faint = 0.2 + 0.8 * ramp(abs(gap(a, 0) - 87), 0, 3)
        drumInk += alpha(
          v * faint,
          rot(angle, x, y, label(two(i), x, y, 11.1, mix(ink, mid, 0.48), -40, 'code')),
        )
      }
    }
    const stack = 1 - ramp(gap(ma, 0), 1, 11)
    function counter(n, dy) {
      return label(two(n), 240, 23 - 4.2 * stack + dy, 15 - 2.6 * stack, '#09071B', 0, 'index')
    }
    drumInk +=
      rect(219, 10 - 1.2 * stack, 42, 26 - 6 * stack, 13, lilac) +
      alpha(1 - q, counter(floor(seconds) - 1, -q * 4)) +
      alpha(q, counter(floor(seconds), 4 * (1 - q)))
    s += alpha(active, drumInk)
  }
  // Minute chapter and hour chapter
  for (let i = 0; i < 60; i++) {
    const a = i * 6,
      big = i % 5 === 0
    const visibility = big ? ramp(gap(a, ma), 12.4, 15) : ramp(gap(a, ma), 9.1, 11.4)
    if (big) {
      s += alpha(
        visibility,
        label(two(i), ...pos(a, 183), 15.5, mix(ink, dim, 0.5 * ambient), -75, 'code'),
      )
      const v = ramp(gap(a, ha), 16, 21) * ramp(gap(a, ma), 9, 12)
      s += alpha(
        v,
        label(String(i / 5 || 12), ...pos(a, 126), 16, mix(lilac, dim, 0.4 * ambient), 0, 'index'),
      )
      s += alpha(ambient, line(pos(a, 210), pos(a, 218), mid, 2.5))
    } else {
      s += alpha(
        visibility,
        line(
          pos(a, 179 + 2 * ambient),
          pos(a, 188 - ambient),
          mix(mid, dim, 0.42 * ambient),
          4.2 - 1.5 * ambient,
        ),
      )
    }
  }
  for (let i = 0; i < 120; i++) {
    const a = i * 3
    const v = ramp(gap(a, ha), 8, 11) * ramp(gap(a, ma), 8, 11)
    if (!v) continue
    const c = i % 10 === 0 ? ice : i % 2 === 0 ? mid : dim
    s += alpha(
      v * (i % 2 ? active : 1),
      line(
        pos(a, i % 10 === 0 ? 146 : i % 2 === 0 ? 150 : 152),
        pos(a, 158),
        mix(c, dim, 0.65 * ambient),
        i % 10 === 0 ? 3.7 - ambient : 2.45 - 0.8 * ambient,
      ),
    )
  }
  // Layout is solved at the two resting positions. Interpolate slot
  // positions across a jump and collapse any wide badges before docking.
  s += instruments(now.ha, now.ma, colors, old, q, ambient)
  const hand = (a, r, w, c) =>
    line(pos(a, 1), pos(a, r - 20), 'black', w + 5) +
    line(pos(a, 1), pos(a, r - 20), c, w) +
    (w > 10 ? line(pos(a, 3), pos(a, r - 20), 'black', w - 8 + ambient * 3) : '')
  const lens = (a, r, n, prior, c, fill) => {
    const [x, y] = pos(a, r)
    const fg = fill ? mix('#0A0D17', c, ambient) : c
    const value = (str, dy) => label(str, x, y + dy, 23, fg, -12, 'lens', 35)
    const digits =
      n === prior ? value(n, 0) : alpha(1 - q, value(prior, -q * 4)) + alpha(q, value(n, 4 * (1 - q)))
    return (
      circle(x, y, 28, 'black') +
      circle(x, y, 24, fill ? mix(c, '#000000', ambient) : 'black') +
      ring(x, y, 24, c, 4 - 1.4 * ambient) +
      digits
    )
  }
  const hc = mix(lilac, mid, 0.06 * ambient),
    mc = mix(ice, mid, 0.04 * ambient)
  s += hand(ha, 126, 17, hc) + hand(ma, 183, 7.5 - 3 * ambient, mc)
  s += lens(ha, 126, hour, old.hour, hc, true) + lens(ma, 183, minute, old.minute, mc, false)
  s +=
    circle(240, 240, 14, 'black') +
    circle(240, 240, 10, mc) +
    circle(240, 240, 5.3 + 1.4 * ambient, '#0A0C16')
  return s
}
// Two real-speed takes. A brief dip to black separates the time samples.
function story(t) {
  if (t < 8.25)
    return {
      time: 36595.5 + t,
      animate: true,
      ambient: 1 - ramp(t, 0.4, 1.02),
      opacity: 1 - ramp(t, 7.86, 8.25),
    }
  return {
    time: 43196.85 + (t - 8.25),
    animate: true,
    ambient: ramp(t, 13.25, 13.94),
    opacity: ramp(t, 8.25, 8.64),
  }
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
    'Loupe.mp4',
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  sharp.concurrency(1)
  // Between ticks or transitions, reuse the last RGBA buffer.
  let previousKey, previousBuffer
  const render = (t) => {
    const opt = story(t)
    const key = [Math.floor(opt.time), ramp(opt.time % 1, 0, 0.36), opt.ambient, opt.opacity].join('/')
    if (key !== previousKey) {
      previousKey = key
      previousBuffer = sharp(Buffer.from(svg(opt, size)))
        .ensureAlpha()
        .raw()
        .toBuffer()
    }
    return previousBuffer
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
    return still(t, 'Loupe-Frame.png')
  }
  for (const [name, options] of Object.entries({
    Active: {},
    AOD: { ambient: 1 },
    Ivory: { theme: 1 },
    Mono: { theme: 2 },
    'Mono-AOD': { theme: 2, ambient: 1 },
    'Ivory-AOD': { theme: 1, ambient: 1 },
    Noon: { time: 43200 },
  })) {
    await still(options, 'Loupe-' + name + '.png')
    if (name === 'Active' || name === 'AOD')
      fs.writeFileSync('Loupe-' + name + '.svg', svg(options, 480))
  }
  if (process.argv.includes('--video')) await movie()
}
module.exports = { frame, svg, story, dialState, slots }
if (require.main === module)
  main().catch((err) => {
    console.error(err)
    process.exit(1)
  })
