// Bundle the exact vector renderer and outlines. No CDN or external files.
const fs = require('node:fs')
const path = require('node:path')
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8')
const vector = read('Carry.cjs')
  .split('const { spawn }')[0]
  .replace(/^const (sharp|fs) = require.*$/gm, '')
  .replace("require('./letters.json')", () => read('letters.json'))
const licenses = read('OFL.txt') + '\n\n' + read('OFL-GoogleSansCode.txt')
const html = read('preview.template.html')
  .replace('/*VECTOR*/', () => vector)
  .replace('<!--LICENSES-->', () => licenses)
fs.writeFileSync('Carry.html', html)
