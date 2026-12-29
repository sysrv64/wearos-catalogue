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
  const { face = 'text', track = 0, width = 500, scale = 1, align = 0, outline = 0 } = options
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
const tau = 2 * PI,
  mod = (x, n) => ((x % n) + n) % n
const names = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
const times = { Overlap: 10 * 3600 + 9 * 60 + 16, Lustre: 10 * 3600 + 8 * 60 + 37.2 }
const white = '#fbfcff'
function colorRamp(c, y1, y2, ...colors) {
  const g = c.createLinearGradient(0, y1, 0, y2)
  colors.forEach((v, i) => g.addColorStop(i / (colors.length - 1), v))
  return g
}
function stroke(c, p, col, w) {
  c.strokeStyle = col
  c.lineWidth = w
  c.stroke(p)
}
// Narrow single-stroke numerals. All dimensions in design units.
const strokes = [
  'M32 6 C15 6 6 17 6 33 L6 115 C6 132 15 142 32 142 C49 142 58 132 58 115 V33 C58 17 49 6 32 6Z',
  'M3 21 L31 8 L31 147',
  'M6 38 V33 C6 15 16 6 32 6 S58 15 58 33 V42 C58 57 53 66 42 78 L16 110 Q6 122 6 137 V142 H62',
  'M6 36 V32 Q6 6 32 6 Q58 6 58 33 V47 Q58 72 33 72 H23 H33 Q58 72 58 98 V115 Q58 142 32 142 Q6 142 6 116 V109',
  'M49 148 V6 H40 L4 101 V105 H66',
  'M59 6 H10 L7 72 C23 54 58 54 58 88 V114 Q58 142 32 142 Q6 142 6 115 V110',
  'M51 2 C39 21 6 69 6 94 V115 C6 132 16 142 32 142 C48 142 58 132 58 115 V93 C58 77 48 66 33 66 Q15 66 9 80',
  'M3 6 H58 V12 L22 146',
  'M32 72 Q7 72 7 47 V31 Q7 6 32 6 Q57 6 57 31 V47 Q57 72 32 72 Q6 72 6 98 V115 Q6 142 32 142 Q58 142 58 115 V98 Q58 72 32 72Z',
  'M13 146 C25 127 58 79 58 54 V33 C58 16 48 6 32 6 C16 6 6 16 6 33 V55 C6 71 16 82 31 82 Q49 82 55 68',
]
function clock(c, t, ink, ambient) {
  const d = two(floor(t / 3600) % 24) + ':' + two(floor(t / 60) % 60)
  const widths = Array.from(d, (ch) => (ch === '1' ? 38 : ch === ':' ? 15 : 64))
  const width = widths.reduce((a, b) => a + b) + 4 * 12
  c.save()
  c.translate(240, 176)
  c.scale(min(1.07, 304 / width), 1.02)
  c.translate(-width / 2, -74)
  c.lineJoin = 'round'
  for (let i = 0; i < 5; i++) {
    const ch = d[i]
    if (ch === ':') {
      for (const y of [48, 99]) disc(c, 7.5, y, ambient ? 5 : 6.8, ink)
    } else {
      const s = strokes[+ch],
        p = (paths[s] ??= new Path2D(s))
      stroke(c, p, ink, ambient ? 5.3 : 11.1)
    }
    c.translate(widths[i] + 12, 0)
  }
  c.restore()
}
// City schedules in minutes after midnight, shifted onto the home day.
// The comparison window always follows the first city.
const routes = [
  { a: 'ALA', b: 'TYO', offset: 240 },
  { a: 'ALA', b: 'DXB', offset: -60 },
  { a: 'ALA', b: 'LON', offset: -300 },
]
function shared(t, route = 0, offset = routes[route].offset) {
  const start = max(480, 480 - offset),
    end = min(1200, 1200 - offset)
  const local = mod(floor(t / 60), 1440)
  const active = local >= start && local < end
  const left = active ? end - local : mod(start - local, 1440)
  return { start, end, local, away: mod(local + offset, 1440), active, left }
}
const hm = (m) => two(floor(m / 60)) + ':' + two(m % 60)
function bezel(c, time, ambient, accent, rect) {
  // Four straight rails and circular corners. Start at 12 o'clock.
  function rim(u) {
    if (!rect) return [sin(u * tau) * 230, -cos(u * tau) * 230, u * tau]
    const a = 83,
      b = 126,
      r = 102,
      arc = (PI * r) / 2,
      q = a + b + arc
    let d = u * 4 * q,
      sign = 1
    if (d >= q * 2) {
      d -= q * 2
      sign = -1
    }
    let x = 0,
      y = 0,
      w = 0
    if (d < a) {
      x = d
      y = -b - r
    } else if (d < a + arc) {
      w = (d - a) / r
      x = a + r * sin(w)
      y = -b - r * cos(w)
    } else if (d < q + b) {
      w = PI / 2
      x = a + r
      y = d - q
    } else if (d < q + b + arc) {
      w = PI / 2 + (d - q - b) / r
      x = a + r * sin(w)
      y = b - r * cos(w)
    } else {
      x = 2 * q - d
      y = b + r
      w = PI
    }
    return [x * sign, y * sign, w + (sign < 0 ? PI : 0)]
  }

  c.save()
  c.translate(240, 240)
  c.lineCap = 'round'
  for (let i = 0; i < 120; i++) {
    const [x, y, angle] = rim(i / 120)
    const elapsed = mod(time - i / 2, 60)
    const glow = elapsed < 12 ? (1 - elapsed / 12) ** 1.25 : 0
    const major = i % 10 === 0
    const length = (major ? 13 : 7) + glow * 6
    c.save()
    c.translate(x, y)
    c.rotate(angle)
    line(
      c,
      0,
      0,
      0,
      length,
      ambient ? (major ? '#474d57' : '#25292e') : major ? '#a8b3c4' : '#47505e',
      major ? 3 : 2,
    )
    if (!ambient) shade(c, glow, () => line(c, 0, 0, 0, length, accent, major ? 3.6 : 2.9))
    c.restore()
  }
  if (!ambient) {
    const [x, y, w] = rim((time % 60) / 60)
    c.translate(x, y)
    c.rotate(w)
    line(c, 0, -1, 0, 19, '#000', 7)
    line(c, 0, -1, 0, 19, white, 4.4)
  }
  c.restore()
}
function phone(c, x, y, s, col) {
  c.save()
  c.translate(x, y)
  c.scale(s / 24, s / 24)
  c.fillStyle = col
  const d =
    'M-11 -6 Q-12 -10 -7 -11 Q-5 -12 -4 -10 L-1 -5 Q0 -3 -3 -1 L-3 0 Q-2 2 1 4 Q2 5 3 3 L5 1 Q6 0 8 1 L12 4 Q14 6 12 9 Q10 13 6 12 Q-6 9 -11 -6Z'
  c.fill((paths[d] ??= new Path2D(d)))
  c.restore()
}
function overlap(c, t, aod, state) {
  const { route = 0, weekday = 'TUE', date = 29, month = 'DEC' } = state
  const { a, b } = routes[route],
    offset = state.offset ?? routes[route].offset
  const { start, end, local, away, left, active } = shared(t, route, offset)
  const blue = aod ? '#6494ba' : '#63c8ff',
    warm = aod ? '#c6875c' : '#ffb25c',
    mint = aod ? '#599f83' : '#54f6bc'
  const ink = aod ? '#b1becf' : white
  bezel(c, t, aod, blue, state.rect)
  if (state.rect) {
    c.save()
    c.translate(240, 240)
    c.scale(0.945, 1.03)
    c.translate(-240, -240)
  }
  lettering(c, weekday + ' ' + month + ' ' + date, 240, 72, 17.5, blue, { face: 'strong', track: 19 })
  clock(c, t, ink, aod)
  if (state.rect) c.restore()
  c.save()
  c.globalAlpha *= state.panel ?? 1
  if (state.rect) {
    c.translate(240, 320)
    c.scale(0.96, 1)
    c.translate(-240, -320)
  }
  // The two daylight-shaped lobes describe chosen calling hours, not sunrise.
  const x0 = 98,
    x1 = 382,
    py = 361,
    span = x1 - x0
  const x = (m) => x0 + (m / 1440) * span
  const card = new Path2D()
  card.roundRect(73, 272, 334, 106, 26)
  if (!aod) {
    c.fillStyle = colorRamp(c, 270, 380, '#20232a', '#101217')
    c.fill(card)
    stroke(c, card, '#30323b', 1.15)
  }
  lettering(c, (state.homeLabel ?? a) + ' ' + hm(local), 157, 297, 16.1, blue, { track: 4, face: 'strong', width: 129 })
  lettering(c, b + ' ' + hm(away), 323, 297, 16.1, warm, { track: 4, face: 'strong', width: 129 })
  const curve = (u, d) => py - 45 * max(0, Math.sin(PI * clamp((u + d - 480) / 720))) ** 0.86
  function lobe(d, color, fill) {
    const p = new Path2D()
    for (let k = 0; k <= 120; k++) {
      const u = 480 - d + k * 6
      p.lineTo(x(u), curve(u, d))
    }
    if (!aod) {
      c.fillStyle = colorRamp(c, 316, 362, fill, '#00000000')
      c.fill(p)
    }
    stroke(c, p, color, aod ? 1.6 : 2.6)
  }
  c.save()
  line(c, x0, py, x1, py, aod ? '#41454d' : '#53565c', 1.5)
  for (let i = 1; i < 8; i++) line(c, x(i * 180), py - 3, x(i * 180), py + 3, '#898e98', 1.2)
  lobe(0, blue, '#1c90f7ba')
  c.save()
  c.beginPath()
  c.rect(x0, 309, span, 60)
  c.clip()
  if (offset < -240) lobe(offset + 1440, warm, '#ff7b22b3')
  lobe(offset, warm, '#ff7b22b3')
  c.restore()
  const common = new Path2D()
  for (let j = start; j <= end; j += 3) common.lineTo(x(j), max(curve(j, 0), curve(j, offset)))
  if (!aod) {
    c.fillStyle = colorRamp(c, 316, py, '#63ffddbd', '#26de9f52')
    c.fill(common)
  }
  line(c, x(start), py, x(end), py, mint, 3.4)
  const current = x(t / 60)
  line(c, current, 313, current, py + 5, ink, 1.8)
  disc(c, current, py, 4.8, ink)
  c.restore()
  const duration = (floor(left / 60) ? floor(left / 60) + 'h ' : '') + two(left % 60) + 'm'
  const note = active ? duration + ' LEFT' : 'IN ' + duration
  const col = active ? mint : ink
  phone(c, 240 - (note.length * 6.25 + 8), 406, 19, col)
  lettering(c, note, 254, 406, 16.1, col, { track: 0, width: 148 })
  c.restore()
}
// One entry per hour, each with its two edge tints and inner reflection.
const palettes = [
  [
    'ff4c89 ff8c67 ffccb9',
    'ff9258 fff3a4 ff6175',
    'ffc064 ff484b ffd8df',
    'ff588a b11c98 ff9143',
    'b60a56 ff517b ffc69a',
    'ff618a 7722bc fc3c77',
    '4f187c d743cb ffb5c5',
    '7643dd 260c68 f491e5',
    '301572 a968fe 5235ac',
    '8756e9 f660b0 ffc6b3',
    'e72686 8224b6 fac8f2',
    'a31367 ff618a f8a1b9',
  ],
  [
    '05a2ba 9dfbf1 f4ffb3',
    '1dd4d7 136aca 68fdeb',
    '0070d6 70a1ff c4efff',
    '439eff 18277c 2390ee',
    '14246d 6355df 7cc8ff',
    '615bff 343475 3ed1ff',
    '1c3187 0175ba 18bde5',
    '319de7 181d7a 75adff',
    '191872 2caeef 257bfa',
    '20d4e1 1545c2 00e1dd',
    '0066ac 45efba 9affed',
    '40f7c9 019fcb 9cfdf7',
  ],
  [
    'ffd670 fff1ee ff6733',
    'ffb652 ee551c fff2ad',
    'f3383f a60c37 ff8152',
    'd6193a ff5649 ffb22f',
    'ff853a 8f102e ff4c00',
    '870e25 ec3144 ffb074',
    'fa3133 9d0508 ff8d51',
    'ff531b ffae34 fffeb8',
    'ffda66 ff471b 982226',
    'ff7a3e ff2a58 ffbf82',
    'ff6e63 a40136 ff8528',
    'ff334a ffa44f fffab0',
  ],
].map((row) =>
  row.map((str) => str.split(' ').map((code) => [0, 2, 4].map((i) => parseInt(code.slice(i, i + 2), 16)))),
)
const texSize = 1024
let field = null
// The intersection with a rounded screen edge along a ray from the pinion.
function edgeRadius(u, v, d) {
  const x = Math.abs(u) / d,
    y = Math.abs(v) / d
  if (x * 240 <= 85 * y) return 240 / y
  if (y * 197 <= 128 * x) return 197 / x
  const projection = 85 * x + 128 * y
  return projection + Math.sqrt(max(0, projection * projection - 85 * 85 - 128 * 128 + 112 * 112))
}
function makeField(c, n, rect) {
  const length = n * n,
    r = new Float32Array(length),
    a = new Uint16Array(length),
    grain = new Int8Array(length)
  const edges = []
  let seed = 3921
  for (let y = 0, j = 0; y < n; y++)
    for (let x = 0; x < n; x++, j++) {
      const u = ((x + 0.5) * 2) / n - 1,
        v = ((y + 0.5) * 2) / n - 1,
        radial = Math.sqrt(u * u + v * v)
      if (radial > (rect ? 1.32 : 1.004)) {
        r[j] = -1
        continue
      }
      const dist = rect && radial > 0 ? min(1, (radial * 240) / edgeRadius(u, v, radial)) : radial
      r[j] = dist
      // Bend the reflected bands through the middle. Each reaches its true bearing at the edge.
      const twist = 0.58 * (1 - min(1, dist * dist))
      const angle = (Math.atan2(u, -v) * 12) / tau - twist + 12
      a[j] = floor(angle * texSize) % (texSize * 12)
      // Subpixel coverage at a fold. Blend only the pixels close to its seam.
      const nearest = Math.round(angle * 5) / 5
      const distance =
        ((((angle - nearest) * tau) / 12) * radial * n * 0.5) / Math.sqrt(1 + 0.37 * radial ** 4)
      if (Math.abs(distance) < 0.56) {
        const mid = nearest * texSize
        edges.push(
          j,
          (Math.floor(mid - 1) + 12 * texSize) % (12 * texSize),
          Math.ceil(mid + 1) % (12 * texSize),
          clamp(distance / 1.12 + 0.5),
        )
      }
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
      grain[j] = (seed >>> 28) - 8
    }
  const tile = typeof document === 'undefined' ? createCanvas(n, n) : document.createElement('canvas')
  tile.width = tile.height = n
  const ctx = tile.getContext('2d'),
    im = ctx.createImageData(n, n)
  return { n, r, a, grain, rect, edges, ctx, im, tile, lut: new Float32Array(texSize * 12 * 6) }
}
function facets(c, n, t, aod, state) {
  if (!field || field.n !== n || field.rect !== state.rect) field = makeField(c, n, state.rect)
  const { im, tile, ctx, r, a, grain, lut } = field,
    buf = im.data
  const cacheKey = [state.palette || 0, aod, floor(t * 12), state.focus ?? 0, state.spark ?? 0].join('/')
  if (field.last === cacheKey) {
    c.drawImage(tile, 0, 0, 480, 480)
    return
  }
  field.last = cacheKey
  const colors = palettes[state.palette ?? 0]
  const cut = ((state.focus ?? t) / 300) % 12,
    beam = ((state.spark ?? t) / 5) % 12
  for (let k = 0; k < 12; k++) {
    const [left, right, inner] = colors[k]
    const opening =
      ramp(cut - k, -0.09, 0.09) * (1 - ramp(cut - k, 0.91, 1.09)) +
      ramp(cut - k + 12, -0.09, 0.09) * (1 - ramp(cut - k + 12, 0.91, 1.09)) +
      ramp(cut - k - 12, -0.09, 0.09) * (1 - ramp(cut - k - 12, 0.91, 1.09))
    for (let j = 0; j < texSize; j++) {
      const q = (j + 0.5) / texSize,
        w = k + q,
        idx = (k * texSize + j) * 6
      const spec = 0.5 + 0.5 * cos(((w - beam) * tau) / 12)
      const fold = (q * 5) % 1
      const specular = (0.75 + 0.25 * spec) * (1 - 0.11 * sin(q * PI))
      const glow = opening * (0.5 - fold)
      const shade = specular * (1 + glow * 0.7) * 1.04
      const gleam = opening * 0.34 * (1 - fold) ** 4
      for (let l = 0; l < 3; l++) {
        const edge = left[l] * (1 - q) + right[l] * q
        const heart = inner[l] * (0.58 + 0.22 * q) + edge * (0.42 - 0.22 * q)
        lut[idx + l] = heart * 0.92 + 16
        lut[idx + l + 3] = edge * shade + gleam * 155 + spec ** 7 * 11
      }
    }
  }
  for (let j = 0, i = 0; j < r.length; j++, i += 4) {
    const u = r[j]
    if (u < 0) continue
    const off = a[j] * 6
    const noise = grain[j] * 0.65
    const bright = aod ? 0.017 + 0.41 * u ** 8 : 1
    const f = u * (1.85 - 0.85 * u)
    for (let l = 0; l < 3; l++) {
      const v = lut[off + l] + (lut[off + l + 3] - lut[off + l]) * f
      buf[i + l] = (v + noise) * bright
    }
    buf[i + 3] = 255
  }
  const edges = field.edges
  for (let e = 0; e < edges.length; e += 4) {
    const j = edges[e],
      a0 = edges[e + 1] * 6,
      a1 = edges[e + 2] * 6,
      z = edges[e + 3]
    const u = r[j],
      f = u * (1.85 - 0.85 * u),
      bright = aod ? 0.017 + 0.41 * u ** 8 : 1
    for (let l = 0; l < 3; l++) {
      const v = lut[a0 + l] * (1 - f) + lut[a0 + l + 3] * f
      const w = lut[a1 + l] * (1 - f) + lut[a1 + l + 3] * f
      buf[4 * j + l] = (v * (1 - z) + w * z + grain[j] * 0.65) * bright
    }
  }
  ctx.putImageData(im, 0, 0)
  c.drawImage(tile, 0, 0, 480, 480)
}
function lustre(c, t, aod, state, n) {
  facets(c, n, t, aod, state)
  c.save()
  c.translate(240, 240)
  c.lineCap = 'round'
  const sec = state.palette === 1 ? '#c7fff3' : '#fff1a2'
  // Needle shanks enter the centre separately from the broad rounded blades.
  for (const [angle, length, width] of [
    [(t * tau) / 43200, 116, 16],
    [(t * tau) / 3600, 192, 12.2],
  ]) {
    c.save()
    c.rotate(angle)
    if (!aod) {
      c.shadowColor = 'rgba(34,4,38,.45)'
      c.shadowBlur = (n / 480) * 8
      c.shadowOffsetY = (3 * n) / 480
    }
    line(c, 0, 0, 0, -45, '#ffffff', aod ? 3.5 : 5)
    line(c, 0, -40, 0, -length, '#fff', aod ? width * 0.6 : width)
    c.restore()
  }
  disc(c, 0, 0, 10.6, '#fff')
  if (!aod) {
    c.save()
    c.globalAlpha *= state.needle ?? 1
    c.rotate((t * tau) / 60)
    line(c, 0, 34, 0, state.rect ? -194 : -232, sec, 2.5)
    c.restore()
  }
  disc(c, 0, 0, 7.8, aod ? '#dcdce7' : sec)
  disc(c, 0, 0, 4.5, '#28132c')
  c.restore()
}
function draw(c, n, state = {}) {
  const { face = 'Overlap', time = times[face], ambient = 0, video = false } = state
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#121316'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  if (state.rect) c.roundRect(43, 0, 394, 480, 112)
  else c.arc(240, 240, 240, 0, tau)
  c.clip()
  const paint = (aod) => {
    const t = mod(aod ? floor(time / 60) * 60 : time, 86400)
    c.fillStyle = '#000'
    c.fillRect(0, 0, 480, 480)
    if (face === 'Overlap') overlap(c, t, aod, state)
    else lustre(c, t, aod, aod ? { ...state, focus: t, spark: t } : state, n)
  }
  if (ambient < 1) paint(false)
  if (ambient > 0) shade(c, ambient, () => paint(true))
  c.restore()
}
function story(face, s) {
  const ambient = ramp(s, 11.6, 12.4) * (1 - ramp(s, 14.2, 14.98))
  if (face === 'Lustre') {
    const change = ramp(s, 2.4, 10.9)
    return {
      face,
      time: times.Lustre + s + change * (900 - 10.9),
      spark: times.Lustre + s,
      needle: 1 - ramp(s, 1.95, 2.4) + ramp(s, 10.9, 11.38),
      video: true,
      ambient,
    }
  }
  const r = Math.min(3, floor(s / 3))
  const opacity = ramp(s % 3, 0, 0.31) * (1 - ramp(s % 3, 2.7, 3))
  return {
    face,
    time: times.Overlap + s,
    video: true,
    ambient,
    route: [0, 2, 1, 0][r],
    panel: s < 0.3 || s > 9.35 ? 1 : opacity,
  }
}
module.exports = { draw, times, story, shared, routes }
