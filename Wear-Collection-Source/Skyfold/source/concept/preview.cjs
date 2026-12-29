// Bundle the Canvas renderer and outlines. No CDN or external files.
const fs = require('node:fs')
const path = require('node:path')
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8')
const vector = read('Skyfold.cjs')
  .split('const { spawn }')[0]
  .replace(/^const .*createCanvas.*require.*$/gm, '')
  .replace("require('./letters.json')", () => read('letters.json'))
const licenses = read('OFL.txt')
const html = read('preview.template.html')
  .replace('CLOUD_DATA', fs.readFileSync(path.join(__dirname, 'cloud.png')).toString('base64'))
  .replace('/*VECTOR*/', () => vector)
  .replace('<!--LICENSES-->', () => licenses)
fs.writeFileSync('Skyfold.html', html)
