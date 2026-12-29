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
const { abs, exp, sqrt, atan2 } = Math
const mix = (a, b, t) => a + (b - a) * t
const times = { Pip: 18 * 3600 + 29 * 60 + 54.3, Runway: 9 * 3600 + 27 * 60 + 53 }
async function init() {}
function tones(g, cols) {
  cols.forEach((col, i) => g.addColorStop(i / (cols.length - 1), col))
  return g
}
function grad(c, x, y, u, v, ...cols) {
  return tones(c.createLinearGradient(x, y, u, v), cols)
}
function glow(c, x, y, r, ...cols) {
  return tones(c.createRadialGradient(x, y, 0, x, y, r), cols)
}
function oval(c, x, y, w, h, col, a = 0, sw = 0) {
  c.beginPath()
  c.ellipse(x, y, w, h, a, 0, tau)
  if (sw) {
    c.strokeStyle = col
    c.lineWidth = sw
    c.stroke()
  } else {
    c.fillStyle = col
    c.fill()
  }
}
function svg(c, path, col, w = 0) {
  const p = new Path2D(path)
  if (w) {
    c.lineWidth = w
    c.strokeStyle = col
    c.stroke(p)
  } else {
    c.fillStyle = col
    c.fill(p)
  }
}
function local(c, x, y, a, fn) {
  c.save()
  c.translate(x, y)
  c.rotate(a)
  fn()
  c.restore()
}
function random(seed) {
  return () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
}
function tile(w, h) {
  const cv = typeof document === 'undefined' ? createCanvas(w, h) : document.createElement('canvas')
  cv.width = w
  cv.height = h
  return cv
}
const tiles = new Map()
function layer(c, name, n, x, y, w, h, fn) {
  const scale = Math.min(n / 480, 5)
  let key = name + '/' + n
  if (!tiles.has(key)) {
    const cv = tile(Math.ceil(w * scale), Math.ceil(h * scale)),
      p = cv.getContext('2d')
    p.scale(scale, scale)
    p.translate(-x, -y)
    fn(p)
    tiles.set(key, cv)
  }
  c.drawImage(tiles.get(key), x, y, w, h)
}
const days = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT']
function stamp(time) {
  return two(floor(mod(time, 86400) / 3600)) + two(floor(mod(time, 3600) / 60))
}
// Long guard hairs over soft underfur. Rays bend away from the bridge of the nose.
function coat(c, x, y, w, h, palette, seed, length = 6, amount = 1, flow = 0) {
  const rand = random(seed)
  local(c, x, y, 0, () => {
    const gradient = glow(c, -w * 0.24, -h * 0.52, w * 1.64, ...palette)
    oval(c, 0, 0, w, h, gradient)
    c.lineCap = 'round'
    const count = w * h * amount * 2.25
    const colors = [
      '#1109060f',
      '#29141316',
      '#3a201111',
      '#fff3cd1b',
      '#fde4b515',
      '#ffdfa114',
      '#fff4e121',
      '#1e100810',
    ]
    for (let k = 0; k < count; k++) {
      const a = tau * rand(),
        rad = sqrt(rand()),
        u = cos(a) * rad,
        v = sin(a) * rad
      const xx = w * u,
        yy = h * v
      const ang =
        atan2(v + 0.28 + flow, u * 0.87 + 0.06) + 0.45 * (rand() - 0.5) + 0.13 * sin(v * 17 + u * 8)
      const l = length * (0.4 + 0.85 * rand()) * (0.52 + rad * 0.53)
      const dx = cos(ang) * l,
        dy = sin(ang) * l
      let color = colors[floor(rand() * colors.length)]
      if (rad > 0.955) color = rand() < 0.6 ? gradient : v < -0.4 ? '#ffecc765' : '#79462b37'
      c.lineWidth = 0.24 + rand() * 0.77
      c.strokeStyle = color
      c.beginPath()
      c.moveTo(xx - dx * 0.6, yy - dy * 0.6)
      c.quadraticCurveTo(xx - dy * 0.11, yy + dx * 0.11, xx + dx * 0.6, yy + dy * 0.6)
      c.stroke()
    }
  })
}
function head(c) {
  for (let side of [-1, 1])
    local(c, side * 97, -46, side * 0.45, () => {
      coat(c, 0, 0, 25, 30, ['#ffe0aa', '#975531', '#3d201a'], 43 + side, 4)
      oval(c, 0, 0, 17, 21, glow(c, 0, -13, 32, '#180f10', '#7c4232', '#dd9e63'))
    })
  coat(c, 0, 0, 117, 96, ['#ffebbc', '#c4874c', '#8d4f2b', '#43221e'], 87, 6.1, 1.6)
  // Warm cheeks and the pale band under the chin.
  coat(c, 0, 41, 106, 61, ['#dda15e', '#ffdfaa', '#e9af6f', '#87502b'], 90, 4.5, 1.8, 0.3)
  oval(c, 0, 46, 92, 57, grad(c, 0, 0, 0, 98, '#ffde9b00', '#ffdfaa09', '#e9af6f11', '#77371833'))
  for (let d of [-1, 1]) disc(c, 67 * d, 31, 33, glow(c, 67 * d, 31, 33, '#ff754467', '#ec713800'))
  for (let side of [-1, 1]) {
    const x = side * 73
    disc(c, x, 21, 44, glow(c, x, 21, 44, '#ffb27caa', '#ff9a663a', '#99562d00'))
    const brow = glow(c, side * 55, -12, 47, '#47210ef2', '#7d432c5a', '#a04b1800')
    disc(c, side * 55, -12, 47, brow)
    oval(c, side * 55, -38, 12, 4, '#f6d3a1bb', side * 0.18)
  }
  for (let side of [-1, 1]) {
    coat(c, side * 26, 32, 43, 32, ['#fff6dc', '#ffe7bb', '#e8ba7f', '#b77144'], 32 + side, 3.4, 1.8)
    for (let j = 0; j < 3; j++) {
      c.save()
      c.scale(side, 1)
      const p = 31 + j * 7
      disc(c, 47 + (j % 2) * 6, p, 1.6, '#875834a9')
      c.lineCap = 'round'
      c.strokeStyle = '#ffeedaac'
      c.lineWidth = 1.35
      c.beginPath()
      c.moveTo(57, p)
      c.quadraticCurveTo(90, p - 8 + j * 4, 134 - j * 7, p - 10 + j * 11)
      c.stroke()
      c.restore()
    }
  }
  c.lineCap = 'round'
  svg(c, 'M0 22 V39 C-3 48 -14 50 -22 44 M0 39 C4 48 14 50 22 44', '#482921', 3.1)
  svg(
    c,
    'M-24 10 C-25 -4 24 -4 24 10 C24 18 11 30 0 30 C-10 30 -24 18 -24 10',
    grad(c, 0, 0, 0, 27, '#604237', '#301d16', '#170f0d'),
  )
  oval(c, -6, 6, 10, 3, '#f3d8bf6c', -0.08)
  disc(c, -14, 12, 3, '#25140e')
  disc(c, 14, 12, 3, '#25140e')
}
function paw(c) {
  coat(c, 0, 0, 29, 49, ['#b57643', '#814424', '#412317', '#281718'], 70, 5, 1.55, 0.7)
  for (let j = -1; j <= 1; j++) {
    const x = 16 * j
    oval(
      c,
      x,
      -34 + 6 * abs(j),
      9,
      14,
      grad(c, x, -48, x, -17, '#442219', '#743d26', '#6e3b1f00'),
      j * 0.18,
    )
    oval(c, x, -46 + 6 * abs(j), 2.3, 4, '#ddb791af', j * 0.18)
  }
}
function body(c) {
  coat(c, 0, 0, 118, 150, ['#cf8b52', '#875336', '#482920', '#231718'], 62, 8, 1.3, 0.65)
  coat(c, 0, -27, 81, 108, ['#704229', '#ebac63', '#aa6835', '#4a2a20'], 84, 7, 1, 0.72)
  oval(c, 0, -72, 87, 48, glow(c, 0, -95, 92, '#251107c9', '#4a1c0e00'))
}
function eye(c, x, y, b, look) {
  local(c, x, y, 0, () => {
    c.lineCap = 'round'
    if (b < 0.16) {
      svg(c, 'M-14 0 Q0 13 14 0', '#342019', 4.3)
      return
    }
    c.scale(1, b)
    oval(c, 0, 0, 17, 18, grad(c, 0, -17, 0, 19, '#2e150f', '#75452a', '#e2aa6e'))
    oval(c, 0, 0, 15, 15.8, grad(c, 0, -14, 0, 16, '#100d0d', '#140c09', '#66321d'))
    disc(c, look, -2, 12, '#0d0b0c')
    oval(c, -4 + look, -8, 4.8, 4.1, '#fff9e8', -0.5)
    disc(c, 7 + look, 2, 2.2, '#ffeab2')
    oval(c, 0, 10, 5, 1.35, '#ebac6e9e')
  })
}
function pearl(c, x, y, r, ambient = false) {
  if (ambient) {
    disc(c, x, y, r, '#ad8e5f', 1.7)
    return
  }
  disc(c, x, y, r * 2.6, glow(c, x, y, r * 2.6, '#ffad47ea', '#fb962761', '#ff700000'))
  disc(
    c,
    x,
    y,
    r,
    glow(c, x - 0.26 * r, y - 0.34 * r, 1.41 * r, '#fffdee', '#fff7b7', '#ffda57', '#f29828'),
  )
  oval(c, x - r * 0.27, y - r * 0.54, r * 0.36, r * 0.14, '#fffefb', -0.35)
}
function water(c) {
  c.fillStyle = grad(c, 240, 0, 240, 480, '#031618', '#0d3836', '#216d63', '#0a3e42', '#051f29')
  c.fillRect(0, 0, 480, 480)
  const rand = random(784)
  for (let i = 0; i < 1200; i++) {
    const x = rand() * 480,
      y = 55 + rand() * 425
    const w = 2 + rand() ** 3 * 57,
      h = rand() * 2
    oval(c, x, y, w, h, rand() < 0.5 ? '#b2ffd411' : '#001f3213', 0.1 * sin(x / 80 + y / 23))
  }
  c.fillStyle = grad(c, 0, 25, 0, 197, '#020f13', '#041f28c9', '#102e3300')
  c.fillRect(0, 0, 480, 215)
  for (let i = 0; i < 42; i++) {
    const x = rand() * 480,
      y = rand() * 440
    disc(c, x, y, 16, glow(c, x, y, 16, '#d5f18b4b', '#bbe86a00'))
    disc(c, x, y, rand() * 1.9, '#fff6c489')
  }
}
function ripples(c, t) {
  const wave = (t / 3) % 1
  for (let j = 0; j < 5; j++) {
    const a = (j + wave) / 5
    shade(c, sin(PI * a), () => {
      c.beginPath()
      c.ellipse(232, 343, 132 + a * 119, 79 + a * 115, -0.22, 0, tau)
      c.strokeStyle = '#a3fbd938'
      c.lineWidth = 1.8
      c.stroke()
    })
  }
  for (let j = 0; j < 22; j++) {
    const x = 240 + cos(j * 5.6 + 0.18) * 201 + sin(0.9 * t + j) * 4,
      y = 282 + sin(j * 5.6) * 152 + 4 * cos(j + 1.2 * t)
    const r = 2 + (1 + cos(j + 1.7 * t))
    shade(c, 0.65 + 0.35 * cos(t * 2 + j), () => {
      disc(c, x, y, r * 4, glow(c, x, y, r * 4, '#fbec6b73', '#d7f67600'))
      disc(c, x, y, r * 0.59, '#fff7be')
    })
  }
}
const arcStrokes = [
  'M0 -34 C-26 -34 -33 -20 -33 0 S-26 34 0 34 S33 20 33 0 S26 -34 0 -34Z',
  'M-18 -19 L2 -33 Q6 -36 6 -30 V34',
  'M-29 -15 C-29 -39 29 -43 29 -17 C29 -2 15 2 -5 11 Q-29 21 -29 33 H29',
  'M-28 -33 H24 L-5 -5 C15 -8 30 -5 30 13 C30 40 -22 40 -29 22',
  'M14 34 V-33 H7 L-31 12 H30',
  'M26 -33 H-23 L-27 -3 C-8 -13 28 -13 28 12 C28 36 -10 41 -28 25',
  'M24 -25 C9 -40 -31 -40 -31 4 C-31 44 30 43 30 12 C30 -12 -15 -15 -30 3',
  'M-27 -33 H28 L-7 34',
  'M0 0 C-36 0 -36 -34 0 -34 C36 -34 36 0 0 0 C-41 0 -41 34 0 34 C41 34 41 0 0 0Z',
  'M-24 25 C-9 40 31 40 31 -4 C31 -44 -30 -43 -30 -12 C-30 12 15 15 30 -3',
].map((p) => new Path2D(p))
function arcTime(c, time, aod, missing) {
  const read = stamp(time)
  const offsets = [-0.776, -0.273, 0.273, 0.776]
  if (read[0] === '1') offsets[0] += 0.067
  for (let j = 0; j < 4; j++) {
    const a = offsets[j]
    local(c, 240 + sin(a) * 179, 240 - cos(a) * 179, a * 0.85, () => {
      c.lineCap = 'round'
      c.lineJoin = 'round'
      c.strokeStyle = aod ? '#b3c2bf' : '#fff9e6'
      c.scale(0.81, 0.88)
      c.lineWidth = aod ? 5.3 : 17.4
      c.stroke(arcStrokes[+read[j]])
    })
  }
  disc(c, 240, 51, 8.8, aod ? '#b99456' : '#ffdd67')
  if (!missing) disc(c, 240, 82, 8.8, aod ? '#b99456' : '#ffdd67')
  else disc(c, 240, 82, 7.8, '#ffdc7090', 1.5)
}
function pip(c, n, time, aod, date) {
  const t = mod(time, 60)
  const rise = ramp(t, 57.3, 60),
    drop = ramp(t, 0, 2.7),
    up = rise + 1 - drop
  const flight = rise > 0 ? 1 : drop < 1 ? -1 : 0
  const blink = max(1 - ramp(abs((t % 5) - 3), 0.035, 0.16), 1 - ramp(min(t, 60 - t), 0.24, 0.52))
  const rock = 0.06 * sin((time * tau) / 5),
    bob = 4 * sin((time * tau) / 4),
    reach = sin(PI * up)
  if (aod) {
    arcTime(c, time, true, false)
    local(c, 240, 250, -0.09, () => {
      c.lineCap = 'round'
      svg(
        c,
        'M-88 -51 Q-126 -85 -113 -28 Q-128 5 -102 41 M88 -51 Q126 -85 113 -28 Q128 5 102 41 M-85 -55 Q0 -121 85 -55',
        '#76573a',
        2,
      )
      for (let s of [-1, 1]) local(c, s * 52, -9, 0, () => svg(c, 'M-14 0 Q0 13 14 0', '#c39f7a', 4))
      oval(c, 0, 13, 16, 10, '#946d4c')
      svg(c, 'M0 20 V29 Q-8 41 -18 34 M0 29 Q8 41 18 34', '#ae805a', 2.4)
      for (let s of [-1, 1])
        for (let i = 0; i < 3; i++) line(c, s * 52, 27 + 8 * i, s * 106, 18 + 15 * i, '#795f43', 1.7)
    })
    pearl(c, 240, 365, 24, true)
    return
  }
  layer(c, 'water', n, 0, 0, 480, 480, water)
  ripples(c, time)
  disc(c, 240, 249, 260, glow(c, 240, 249, 260, '#00162500', '#00152500', '#00182578'))
  arcTime(c, time, false, false)
  const x = 241 + sin((time * tau) / 6) * 5
  const hx = x - 6 + 6 * flight * reach
  const hy = 249 + bob + 20 * up
  const by = 374 + bob
  oval(c, x, 337, 180, 151, glow(c, x, 335, 180, '#000f10c6', '#03191a91', '#06282700'))
  local(c, x + 12, 420 + bob, rock + 0.13, () => layer(c, 'body', n, -132, -164, 264, 328, body))
  oval(c, hx + 4, hy + 86, 102, 43, glow(c, hx, hy + 69, 96, '#260f0bc0', '#381d1073', '#2c130500'))
  local(c, hx, hy, -0.086 + rock + 0.12 * flight * reach, () => {
    layer(c, 'head', n, -144, -111, 288, 224, head)
    for (let side of [-1, 1]) eye(c, side * 56, -9 - up * 4, 1 - blink, flight * reach * 2.8)
  })
  // The path passes outside the cheek, over the ear and between the numerals.
  const px = mix(x, 240, up) + flight * (160 * reach + 22 * sin(tau * up)),
    py =
      mix(by, 82, up) -
      12 * reach -
      14 * sin((up - 0.55) * PI) * reach +
      24 * ramp(up, 0.65, 0.85) * (1 - ramp(up, 0.85, 1))
  const flare = exp(-Math.pow(min(t, 60 - t) * 5, 2))
  shade(c, flare, () => disc(c, 240, 82, 68, glow(c, 240, 82, 68, '#fffad8', '#ffc1405a', '#ffc50000')))
  pearl(c, px, py, mix(33, 8.8, ramp(up, 0, 0.82)))
  disc(c, px, py, 97, glow(c, px, py, 97, '#ffefe31a', '#ffb93824', '#ffb21800'))
  for (let s of [-1, 1]) {
    local(
      c,
      x + s * (52 + reach * 24 + up * 10),
      by + 27 - reach * 33 - up * 8,
      -s * (0.49 - 0.35 * reach) + rock,
      () => layer(c, 'paw', n, -42, -58, 84, 116, paw),
    )
  }
  for (let k = 0; k < 7; k++) {
    let y = 417 + 15 * k + 2 * sin(time * 2 + k)
    c.fillStyle = grad(c, 0, y, 0, y + 31, '#065a691c', '#0239475a')
    c.beginPath()
    c.moveTo(0, y)
    for (let x = 0; x <= 485; x += 4)
      c.lineTo(x, y + sin(x * 0.06 + k + time * 1.2) * 5 + cos(0.025 * x + time) * 6)
    c.lineTo(490, 500)
    c.lineTo(0, 500)
    c.fill()
    c.strokeStyle = '#9ce8e429'
    c.lineWidth = 1.3
    c.stroke()
  }
}
function draw(c, n, state = {}) {
  const {
    face = 'Pip',
    time = times[face],
    ambient = false,
    date = new Date(2026, 11, 29),
    video = false,
  } = state
  c.save()
  c.clearRect(0, 0, n, n)
  if (video) {
    c.fillStyle = '#111417'
    c.fillRect(0, 0, n, n)
  }
  c.scale(n / 480, n / 480)
  c.beginPath()
  c.arc(240, 240, 240, 0, tau)
  c.clip()
  c.fillStyle = '#000'
  c.fillRect(0, 0, 480, 480)
  const t = ambient ? floor(time / 60) * 60 : time
  if (face === 'Pip') pip(c, n, t, ambient, date)
  else runway(c, n, t, ambient, date, state)
  c.restore()
}
function story(face, t) {
  return { face, time: times[face] - 1.8 + t, video: true }
}

// Runway. The starting line is s=0. The visible road holds the next 20 s.
const athletic = [
  'M0 -86 C-21 -86 -29 -71 -29 -50 V50 C-29 71 -21 86 0 86 S29 71 29 50 V-50 C29 -71 21 -86 0 -86Z',
  'M-25 -60 L6 -86 V92',
  'M-29 -46 V-52 C-29 -75 -18 -86 0 -86 C20 -86 29 -74 29 -50 L29 -37 C29 -19 20 -7 5 6 L-12 22 Q-29 38 -29 60 V85 H36',
  'M-30 -53 Q-30 -86 0 -86 Q29 -86 29 -53 V-32 Q29 -2 2 -2 H-9 H2 Q29 -2 29 28 V52 Q29 86 0 86 Q-30 86 -30 51',
  'M21 93 V-85 H10 L-33 26 L-33 35 H39',
  'M33 -85 H-24 L-28 -3 C-17 -15 28 -25 28 19 V54 Q28 86 0 86 Q-29 86 -29 53',
  'M28 -53 Q28 -86 0 -86 Q-29 -86 -29 -48 V51 C-29 74 -19 86 0 86 Q29 86 29 51 V25 Q29 -8 0 -8 Q-28 -8 -29 23',
  'M-35 -85 H29 V-73 C29 -45 -17 -6 -17 70 V93',
  'M0 -3 Q-27 -3 -27 -34 V-54 Q-27 -86 0 -86 Q27 -86 27 -54 V-34 Q27 -3 0 -3 Q-30 -3 -30 29 V49 Q-30 86 0 86 Q30 86 30 49 V29 Q30 -3 0 -3 Z',
  'M-28 53 Q-28 86 0 86 Q29 86 29 48 V-51 C29 -74 19 -86 0 -86 Q-29 -86 -29 -51 V-25 Q-29 8 0 8 Q28 8 29 -23',
].map((p) => new Path2D(p))
const lime = '#d6ff42',
  ice = '#62f6ef'
function interval(t) {
  const u = mod(t, 90),
    go = u < 60
  return { go, remain: (go ? 60 : 90) - u, accent: go ? lime : ice, age: go ? u : u - 60 }
}
function flares(c, go) {
  const accent = go
    ? ['#66762b', '#243b2c', '#10221e', '#030a0b']
    : ['#247e7b', '#173937', '#0c212a', '#03080c']
  c.fillStyle = glow(c, 240, 313, 332, ...accent)
  c.fillRect(0, 0, 480, 480)
  const rnd = random(442)
  for (let i = 0; i < 18000; i++) {
    c.fillStyle = rnd() < 0.5 ? '#00000024' : '#d4fff013'
    c.fillRect(rnd() * 480, rnd() * 480, 0.75, 0.75)
  }
  for (let i = 0; i < 60; i++) {
    let a = (i * tau) / 60
    if (cos(a) < -0.28 || cos(a) > 0.5) continue
    local(c, 240, 240, a, () => {
      line(c, 0, -221, 0, i % 5 ? -216 : -207, i % 5 ? '#c0deca72' : '#f2ffeede', i % 5 ? 1.6 : 3)
    })
  }
}
function poly(c, pts, col) {
  c.beginPath()
  c.moveTo(...pts[0])
  for (let i = 1; i < pts.length; i++) c.lineTo(...pts[i])
  c.closePath()
  c.fillStyle = col
  c.fill()
}
function road(c, t, slice = null, overrideVx = null, overrideFinish = null) {
  const { go, remain, age } = interval(t)
  const now = go ? lime : ice,
    next = go ? ice : lime
  const turn = sin((t * tau) / 30 + 0.35)
  function at(s, k) {
    const z = 1 / (1 + s / 4.85)
    const a = 1 - z
    const x = 240 + (sin(a * 1.73 * PI - 0.18) - sin(-0.18)) * 101 * a + turn * 146 * a * (1 - a)
    return [
      x + 162 * z * k * ramp(s, 22, 13),
      286 + 144 * z + 12 * sin((t * tau) / 30) * k * z * (1 - z),
    ]
  }
  function ribbon(s0, s1, left, right, col, segments = 45) {
    const points = []
    for (let j = 0; j <= segments; j++) points.push(at(mix(s0, s1, j / segments), left))
    for (let j = segments; j >= 0; j--) points.push(at(mix(s0, s1, j / segments), right))
    poly(c, points, col)
  }
  const [roadVx, vy] = at(20, 0)
  const vx = overrideVx ?? roadVx

  // Distant silhouettes recede into the haze of the bend.
  if (!slice || slice === "terrain") {
  const lo = slice ? -100 : 0, hi = slice ? 580 : 480
  for (let k = 0; k < 3; k++) {
    c.beginPath()
    c.moveTo(lo, 500)
    for (let i = lo; i <= hi; i += 2) {
      const u = i - vx
      c.lineTo(
        i,
        309 +
          k * 8 +
          sin(u * 0.044 + 2 * k) * 4 +
          sin(u * 0.1) * 1.8 -
          abs(u) * 0.15 +
          sin(i * 0.31) * 0.9 +
          cos(i * 0.18) * 1.5,
      )
    }
    c.lineTo(hi, 500)
    c.fillStyle = ['#0722265b', '#04171c85', '#041514a1'][k]
    c.fill()
  }
  }
  if (!slice || slice === 'halo') disc(c, vx, vy, 161, glow(c, vx, vy, 161, now + 'b0', now + '20', now + '00'))
  if (!slice || slice === 'track') {
  for (let part of [0, 1]) {
    const from = part ? remain : max(-1.42, -age),
      to = part ? 21 : min(remain, 21)
    if (from > to) continue
    const tint = part ? next : now
    if (!part && age < 1.42) ribbon(-1.42, -age, -1, 1, go ? '#164243' : '#404e1e')
    ribbon(from, to, -1, 1, part ? (go ? '#164243' : '#404e1e') : go ? '#273a19' : '#102f31')
    for (let side of [-1, 1]) {
      for (let i = 0; i < 6; i++) {
        const l = 0.74 + i * 0.045
        ribbon(from, to, l * side, (l + 0.047) * side, tint + ['08', '12', '24', '40', '75', 'cd'][i])
      }
      ribbon(from, to, side * 0.99, side * 1.011, '#eefff4')
      for (let j = 0; j < 4; j++) {
        const x = 1.04 + j * 0.07
        ribbon(from, to, x * side, (x + 0.06) * side, tint + ['79', '47', '2a', '10'][j])
      }
      for (let j = 1; j <= 3; j++)
        ribbon(from, to, j * 0.21 * side, (j * 0.21 + 0.006) * side, tint + '4c')
    }
  }
  for (let i = 20; i >= -1; i--) {
    const s = i - mod(t, 1),
      tint = s < remain ? now : next
    if (s < -1.36) continue
    const heavy = mod(floor(t) + i, 5) === 0
    ribbon(s, s + 0.035, -0.99, 0.99, tint + (heavy ? '9e' : '60'), 2)
    for (const d of [-1, 1]) ribbon(s, s + 0.045, d * 0.96, d * (heavy ? 0.54 : 0.74), tint, 2)
    ribbon(s, s + 0.33, -0.012, 0.012, '#fbffdddb', 3)
  }
  if (remain < 20 || age < 1.1) {
    c.save()
    c.globalAlpha = min(ramp(remain, 20, 15) + 1 - ramp(age, 0.7, 1.1), 1)
    const s = age < 1.1 ? -age : remain
    ribbon(s - 0.075, s + 0.08, -1.14, 1.14, '#fffef8', 2)
    for (let d of [-1, 1]) {
      const [x, y] = at(s, d * 1.09)
      const h = 62 / (1 + s / 4.85)
      line(c, x, y, x, y - h, '#faffde', max(1, h / 14))
      disc(c, x, y - h, h * 0.54, glow(c, x, y - h, h * 0.54, '#ffffffdd', next + '6c', next + '00'))
      disc(c, x, y - h, h * 0.094, '#fff')
    }
    c.restore()
  }
  }
  const u = 1 - ramp(remain, 10, 21)
  const rgb = (col) => [1, 3, 5].map((i) => parseInt(col.slice(i, i + 2), 16))
  const dst = rgb(next)
  const finish = overrideFinish ?? (
    '#' +
    rgb(now)
      .map((v, i) =>
        Math.round(mix(v, dst[i], u))
          .toString(16)
          .padStart(2, '0'),
      )
      .join(''))
  if (!slice || slice === 'horizon_band') {
  const hz = grad(c, 0, vy - 5, 0, vy + 17, '#06231c00', finish + '25', '#15332b00')
  c.fillStyle = hz
  c.fillRect(0, vy - 5, 480, 22)
  }
  if (!slice || slice === 'horizon') {
  disc(c, vx, vy, 74, glow(c, vx, vy, 74, finish + 'fa', finish + '77', finish + '22', finish + '00'))
  disc(c, vx, vy, 37, glow(c, vx, vy, 37, '#ffffe5', finish + 'a7', finish + '00'))
  oval(
    c,
    vx,
    vy,
    110,
    2.6,
    grad(
      c,
      vx - 110,
      vy,
      vx + 110,
      vy,
      finish + '00',
      finish + '28',
      '#ffffedcc',
      finish + '24',
      finish + '00',
    ),
  )
  }
  if (!slice || slice === 'foreground') {
  const d = at(0, 0)[1]
  c.fillStyle = grad(c, 0, 413, 0, 480, '#03090a00', '#020806b0', '#010505')
  c.fillRect(0, 410, 480, 70)
  for (let j = 0; j < 2; j++) {
    const y = d + 9 - j * 18
    poly(
      c,
      [
        [213, y + 4],
        [240, y - 9],
        [267, y + 4],
        [267, y + 13],
        [240, y],
        [213, y + 13],
      ],
      j ? '#f8ffef' : now,
    )
  }
  }
  if (!slice || slice === 'pulse') shade(c, 1 - ramp(age, 0, 0.68), () =>
    disc(c, 240, 430, 160, glow(c, 240, 430, 160, now + 'ab', now + '00')),
  )
}
function athlete(c, go, col) {
  c.lineCap = 'round'
  c.lineJoin = 'round'
  if (go) {
    disc(c, 8, -14, 4.4, col)
    svg(c, 'M-16 -3 L-7 -10 L4 -6 L10 1 L17 -4 M4 -6 L-4 4 L-12 12 L-21 10 M-4 4 L6 8 L3 18', col, 4.2)
  } else {
    disc(c, 3, -15, 4.4, col)
    svg(c, 'M-10 2 L-8 -5 L1 -9 L6 0 L13 2 M1 -9 L-2 4 L-10 17 M-2 4 L6 9 L10 18', col, 4.2)
  }
}
function runway(c, n, time, aod, date, state) {
  const t = state.session ?? time
  const { go, remain, accent } = interval(t)
  if (!aod) {
    const a = ramp(interval(t).age, 0, 0.72)
    if (a < 1) layer(c, 'sky' + !go, n, 0, 0, 480, 480, (p) => flares(p, !go))
    shade(c, a, () => layer(c, 'sky' + go, n, 0, 0, 480, 480, (p) => flares(p, go)))
    road(c, t)
    local(c, 164, 74, 0, () => athlete(c, go, accent))
    lettering(c, go ? 'RUN' : 'WALK', 224, 75, 16.5, '#edfae8', { track: 45, face: 'strong', width: 65 })
    const s = Math.ceil(remain)
    lettering(c, two(floor(s / 60)) + ':' + two(s % 60), 304, 75, 18, accent, {
      track: 10,
      face: 'strong',
      width: 76,
    })
  }
  const text = stamp(time)
  for (let i = 0; i < 4; i++) {
    const inner = i === 1 || i === 2
    local(c, [101, 186, 294, 379][i], 202, 0, () => {
      c.scale(0.947, inner ? 0.975 : 0.83)
      c.lineJoin = 'round'
      c.lineCap = 'butt'
      c.strokeStyle = aod ? '#aab9b4' : '#f5ffec'
      c.lineWidth = aod ? 6 : 16.5
      c.stroke(athletic[text[i]])
    })
  }
  for (let k of [-1, 1]) disc(c, 240, 202 + k * 22, 7, aod ? '#819279' : accent)
  if (aod) {
    lettering(c, days[date.getDay()] + ' ' + two(date.getDate()), 240, 75, 16, '#8c9a8b', { track: 55 })
    for (const d of [-1, 1])
      svg(c, d < 0 ? 'M132 422 Q202 334 234 335' : 'M348 422 Q259 335 234 335', '#3c503b', 2.5)
    svg(c, 'M222 394 L240 384 258 394', '#9aaf62', 5)
  }
}
module.exports = { draw, times, story, init, interval, stamp }

// Native port adapter exposes source drawing functions; optional road layer selection
// and coordinate overrides are used only for the memory-bounded native port. Normal draw is unchanged.
module.exports.native={athletic, road, flares, athlete, lettering, days, lime, ice, ramp, two, svg, disc};
