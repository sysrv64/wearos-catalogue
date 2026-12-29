// Unify overlapping contours so the hollow ambient variant has no internal seams.
const { Path2D } = require('@napi-rs/canvas')
const table = require('./letters.json')
for (const key of Object.keys(table)) {
  if (!['text', 'main'].includes(key)) {
    delete table[key]
    continue
  }
  for (const c of Object.keys(table[key])) {
    if (!'0123456789'.includes(c) && key === 'main') {
      delete table[key][c]
      continue
    }
    const g = table[key][c]
    g[0] = new Path2D(g[0]).simplify().asWinding().toSVGString()
  }
}
require('fs').writeFileSync(__dirname + '/letters.json', JSON.stringify(table))
