const { draw, times, story, meeting } = require('./studio.cjs')
const { createCanvas } = require('@napi-rs/canvas')
const face = require('node:worker_threads').workerData?.face || process.argv[2]
if (!Object.hasOwn(times, face)) throw Error('Select Pluck.')
const detail = require('node:worker_threads').workerData?.detail ?? process.argv.includes('--detail')
const directory = require('node:path').resolve(__dirname, '..', face)
require('node:fs').mkdirSync(directory, { recursive: true })
const prefix = directory + '/' + face
const { spawn } = require('node:child_process')
const fs = require('node:fs')

const { once } = require('node:events')
const { Worker, isMainThread, parentPort } = require('node:worker_threads')
function raw(state, n) {
  const cv = createCanvas(n, n)
  draw(cv.getContext('2d'), n, state)
  return Buffer.from(cv.data())
}
async function still(state, name) {
  const n = 2400
  const cv = createCanvas(n, n)
  draw(cv.getContext('2d'), n, state)
  fs.writeFileSync(name, cv.toBuffer('image/png'))
}
if (!isMainThread) {
  parentPort.on('message', async ({ t, n }) => {
    const pixels = Uint8Array.from(
      raw(
        detail
          ? { time: 10 * 3600 + 9 * 60 + 19.38 + t / 5, detail: true, video: true }
          : story(face, t),
        n,
      ),
    )
    parentPort.postMessage(pixels, [pixels.buffer])
  })
}
async function movie() {
  const fps = 60,
    frames = (detail ? 10 : 15) * fps,
    size = 1080,
    chunk = 4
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
    prefix + (detail ? '-Detail.mp4' : '.mp4'),
  ]
  const proc = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] })
  const result = once(proc, 'close')
  const workers = Array.from({ length: chunk }, () => new Worker(__filename, { workerData: { face, detail } }))
  try {
    for (let i = 0; i < frames; i += chunk) {
      const batch = await Promise.all(
        workers.slice(0, frames - i).map(async (w, j) => {
          w.postMessage({ t: (i + j) / fps, n: size })
          return (await once(w, 'message'))[0]
        }),
      )
      for (const pixels of batch) if (!proc.stdin.write(pixels)) await once(proc.stdin, 'drain')
      if (i % 60 === 0) console.log(i, 'of', frames)
    }
  } finally {
    proc.stdin.end()
    await Promise.all(workers.map((w) => w.terminate()))
  }
  if ((await result)[0]) throw Error('FFmpeg export failed')
}
async function main() {
  if (detail || process.argv.includes('--video')) return movie()
  await still({ face, time: meeting }, prefix + '-Unison.png')
  for (const ambient of [0, 1])
    await still({ face, ambient }, prefix + (ambient ? '-AOD' : '-Active') + '.png')
}
if (isMainThread)
  main().catch((e) => {
    console.error(e)
    process.exitCode = 1
  })
