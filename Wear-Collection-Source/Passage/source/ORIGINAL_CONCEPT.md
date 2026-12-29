# Passage

A commuter's clock for a round OLED display. Read the hour on top and minutes below. The gap between them is a tiny transit map.

> Original prototype design notes. Generate the at-home, leave-now and walking preview frames from the editable renderer; the images are not stored in this source tree.

At 10:09 you have six minutes left at home. The 10:23 train is an eight-minute walk away. When the white dot reaches the walking figure at 10:15, the label changes to **Now**. The figure walks toward the train. The planned time of leaving stays above the house. At departure the line disappears and the clock recenters.

The map shows scheduled progress. The animation compresses fourteen minutes into fifteen seconds and pauses at the decisions. No location, timetable or sensor data is read. The original prototype is a visual demo; the watch-face implementation is in the parent folder.

## Design

The reference points were the two-line [Big Time on Pixel Watch](https://9to5google.com/2022/11/27/google-pixel-watch-faces/) and the curved information slots of [Analog Arcs on Pixel Watch 2](https://9to5google.com/2023/10/31/pixel-watch-2-face-ranking/). The route crosses the dial so the endpoints occupy the gaps to the left and right of the time. Left and right lengths represent different durations. Neither is a distance scale.

The dial uses 480 logical units. The active PNGs have transparent corners and a black disc. Both SVGs contain editable paths. Ambient mode removes the badge fills, animation and moving point, and traces the numbers with a 2.6-unit line. The two modes use the same layout. Iris is an alternative blue and lilac palette.

## Reproduce

Use Node.js 24 and npm. Video also requires FFmpeg on PATH with libx264. From the face directory (the parent of this document), run the following commands. Renders go to the current working directory and replace files of the same name there.

```sh
npm install --prefix source
node source/test.cjs
mkdir -p build
cd build
node ../source/Passage.cjs --video
node ../source/Passage.cjs --frame 6.6
```

Omit `--video` for stills only. Use `--frame` with a value from 0 to 15 for one PNG. All preview assets were drawn in code. The SVG generator, articulated walker, motion timeline and export logic live in `source/Passage.cjs`. The tests check the timeline, midnight wrap, and sample dial bounds and lit areas. They do not measure hardware battery life.

To draw another trip from the package root, use the following example.

```js
const {svg} = require('./source/Passage.cjs')
const face = svg({now: 8*60+12, train: 8*60+28, walk: 10, lead: 12, theme: 1}, 480)
require('node:fs').writeFileSync('example.svg', face)
```

Use minutes on a continuous timeline across midnight. Set `ambient: 1` and supply whole minutes for the static low-light view. Set `rest: 1` outside the trip window. The storyboard has absolute demo times, so update the keyframes in `story()` along with `trip` for a different movie. For a real commute add a boarding margin to the walk estimate. The demo assumes zero margin.

## Credits

Original dial geometry, icons and animation for Passage. Independent concept, unaffiliated with Google. Pixel Watch and Google Sans are names of Google products.

[Google Sans](https://fonts.google.com/specimen/Google+Sans) Regular 400 and Medium 500, version 14.000, from Google Fonts. Copyright 2025 The Google Sans Project Authors. The included outlines in `source/letters.json` carry the [SIL Open Font License 1.1](../../../Licenses/Wear-Collection-Source/Passage/source/OFL.txt). No font installation is required. To rebuild the cache, install FontTools and run `python3 source/type.py Regular.ttf Medium.ttf` with the two original files linked in [font sources](font-sources.txt).

Rendering tools are external dependencies. [Sharp](https://sharp.pixelplumbing.com/) rasterizes the SVG, [FFmpeg](https://ffmpeg.org/) encodes the silent preview and [FontTools](https://fonttools.readthedocs.io/) reads the outlines.
