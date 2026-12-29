# Detent

[Open the clock](Detent.html) · [Watch the movement](Detent.mp4) · [Design data](face.json)

| Carbon | Atlantic | Moss |
| --- | --- | --- |
| ![Carbon](Detent-Active.png) | ![Atlantic](Detent-Atlantic.png) | ![Moss](Detent-Moss.png) |
| ![Carbon ambient](Detent-AOD.png) | ![Atlantic ambient](Detent-Atlantic-AOD.png) | ![Moss ambient](Detent-Moss-AOD.png) |

## Reading the dial

Two hands show hours and minutes. The outer ring carries sixty inward-facing teeth. One enamelled tooth points to the seconds. It passes six at 30 seconds, right beside the lever that releases the ring.

At six, the balance swings under a fixed bridge. A spiral spring follows the inner hub while its outer tip stays put. The small lever below the opening rises just before the ring steps. Compare [release](Detent-Release.png) with [rest](Detent-Detail.png). In ambient mode the opening becomes a luminous 6.

## Try it

Open Detent.html directly in a browser. Live follows local time. Demo loops through a minute starting at the time shown in the still. Tap the dial for a close-up. Slow motion repeats the passage through 30 seconds at one fifth speed. Pause and drag the slider to examine the lever. AOD returns to a full view. The 15-second movie includes five seconds of slow motion.

## Porting notes

The canvas has a logical diameter of 480 units. The central pivot is at (240, 240) and the balance pivot at (240, 343). Measure angles clockwise from twelve. For local seconds t, hour and minute angles are t / 120 and t / 10 degrees. Ambient mode rounds t down to the current minute.

The drive function maps fractional seconds to the mechanism. The lever lifts from 760 to 858 ms. The ring moves by 6 degrees from 858 to 954 ms and then the lever settles. The balance oscillates at 2 Hz in the illustration. The gearing, return spring and jewel are visual details. No physical or engineering validation of this mechanism is implied.

The plate is cached by render resolution and finish. For a watch port, separate static artwork, moving ring, lever, wheel, bridge, hands and ambient dial. The coloured tooth alone can indicate seconds on a device that supports only one update per second. Test readability, power consumption and supported transforms on target hardware. This archive contains an offline concept with no Wear OS installation package.

## Rebuild

Use Node.js 24 and npm from this directory. Install FFmpeg with libx264 for the movie. Exports overwrite files of the same name.

```sh
npm install --prefix source
node source/test.cjs
node source/preview.cjs
node source/Detent.cjs
node source/Detent.cjs --video
```

The HTML embeds the renderer and letter outlines. Regenerate it after edits. Tests cover every second boundary in a day, lever timing over one second, the 900 movie states and selected active and ambient renderings.

For a custom image save the snippet as source/sample.cjs, then run node source/sample.cjs. The three finishes are indexed from zero.

```js
const { createCanvas } = require('@napi-rs/canvas')
const { draw } = require('./Detent.cjs')
const cv = createCanvas(1200,1200)
draw(cv.getContext('2d'),1200,{time:10*3600+8*60+30.3,theme:1,zoom:0,ambient:0})
require('node:fs').writeFileSync('sample.png',cv.toBuffer('image/png'))
```

## Credits

Original dial, tooth geometry, movement illustration and animation drawn in code. Some canvas, preview and export helpers are shared with the earlier Skyfold study.

[Barlow Condensed](https://github.com/jpt/barlow) Regular and Bold © 2017 The Barlow Project Authors. See the included [SIL Open Font License 1.1](source/OFL.txt). The outlines can be rebuilt using FontTools with python3 source/type.py BarlowCondensed_400Regular.ttf BarlowCondensed_700Bold.ttf. The Node renderer uses @napi-rs/canvas. FFmpeg is an external tool.
