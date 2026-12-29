// Bundle the Canvas renderer and outlines. No CDN or external files.
const fs = require('node:fs')
const path = require('node:path')
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8')
const vector = read('Detent.cjs')
  .split('const { spawn }')[0]
  .replace(/^const .*createCanvas.*require.*$/gm, '')
  .replace("require('./letters.json')", () => read('letters.json'))
const licenses = read('OFL.txt')
const html = read('preview.template.html')
  .replace('/*VECTOR*/', () => vector)
  .replace('<!--LICENSES-->', () => licenses)
fs.writeFileSync('Detent.html', html)
