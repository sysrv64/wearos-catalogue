const fs = require('node:fs'),
  path = require('node:path')
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8')
const code = read('studio.cjs')
  .split('module.exports')[0]
  .replace(/^const .*createCanvas.*require.*$/gm, '')
  .replace("require('./letters.json')", () => read('letters.json'))
  .replace("require('./route.json')", () => read('route.json'))
  .replace('__TERRAIN__', () => fs.readFileSync(path.join(__dirname, 'terrain.webp')).toString('base64'))
const licenses = ['../LICENSE', 'fonts/Inter-OFL.txt']
  .map(read)
  .join('\n\n')
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
for (const face of ['HighPass']) {
  const json = JSON.parse(read('../' + face + '/face.json'))
  const page = read('preview.template.html')
    .replaceAll('__NAME__', face)
    .replace('__DESC__', json.idea)
    .replace('/*VECTOR*/', () => code)
    .replace('<!--LICENSES-->', () => licenses)
  fs.writeFileSync(path.join(__dirname, '..', face, face + '.html'), page)
}
