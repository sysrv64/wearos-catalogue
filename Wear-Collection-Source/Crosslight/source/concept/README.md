# Crosslight

[Open the standalone preview](Crosslight.html) · [Play the motion study](Crosslight.mp4) · [Design data](face.json)

| Prism | Ember | Glacier |
| --- | --- | --- |
| ![Prism](Crosslight-Active.png) | ![Ember](Crosslight-Ember.png) | ![Glacier](Crosslight-Glacier.png) |
| ![Prism ambient](Crosslight-AOD.png) | ![Ember ambient](Crosslight-Ember-AOD.png) | ![Glacier ambient](Crosslight-Glacier-AOD.png) |

## Two minutes of light

The facets are a clock. In an even minute the highlight moves from left to right. In the following minute it travels back. Both passes cross the middle at 30 seconds. The moving edges fan out from the highlight and pivot below the digits.

The narrow time numerals are drawn from ten original stroke paths. The date uses a small set of Lato outlines. In ambient mode, the fills disappear and the two crossing edges settle at the center. The date and time stay in place.

## Preview

Open Crosslight.html locally. Live uses the device clock and local date. Real time plays a two-minute sample at normal speed. The accelerated option plays it in twelve seconds. Drag the slider in either demo to inspect a frame. Switch palettes or toggle AOD at any time. The movie includes two fades and a 10× sweep. Its two-minute sample starts at 10:08:30.

## Rendering and porting

The standalone browser demo and exports share source/Crosslight.cjs. Run the following from this directory with Node.js 24 and npm. For the optional movie install FFmpeg with libx264 on PATH.

```sh
npm install --prefix source
node source/test.cjs
node source/preview.cjs
node source/Crosslight.cjs --video
```

Omit --video for stills only. Rebuilding replaces the matching exports. The tests check all 1,440 minutes, ambient stability, gradient references, the film frame sequence and six raster states.

The coordinate system is 480 × 480. Local seconds since midnight drive the horizontal position. For t ≥ 0, set u = (t % 120) / 60 and x = 168 + 144 × (1 − |u − 1|). The crossing sits at (x, 350). In ambient mode set x to 240 and skip the coloured background. The glass function contains the plane geometry. The themes array contains nine colours per palette. For a limited renderer, sample the folds independently of the date and time and reuse the frames in reverse order on odd minutes.

Example from the project root, with palette indices 0 through 2 and ambient values 0 or 1.

```js
const {svg} = require('./source/Crosslight.cjs')
const state = {time: 18*3600+27*60+14, date: 'MON, DEC 28', theme: 1, ambient: 0}
require('node:fs').writeFileSync('custom.svg',svg(state,480))
```

This is a visual concept. No APK, Wear OS implementation, ambient power measurements or hardware testing are included.

## Credits

Independent design inspired by the LG G3 era and QuickCircle. All facets, highlights and clock digits were drawn in code. No LG assets are bundled. Basic SVG and export helpers come from the earlier Perch study.

Date lettering uses [Lato Regular](https://www.latofonts.com/), copyright 2010–2014 tyPoland Łukasz Dziedzic. See [SIL OFL 1.1](source/OFL.txt). The included outline cache can be regenerated with FontTools via `python3 source/type.py Lato_400Regular.ttf`. Sharp and FFmpeg are external rendering tools.
