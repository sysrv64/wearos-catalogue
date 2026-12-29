# Carry

Open [Carry.html](Carry.html) in a browser. The single file contains the vector renderer, the outlines and the font licenses. No server or internet connection is required.

| Glacier | Ambient | Ivory |
| --- | --- | --- |
| ![Active](Carry-Active.png) | ![Ambient](Carry-AOD.png) | ![Ivory](Carry-Ivory.png) |

[Motion study](Carry.mp4) · [Mono](Carry-Mono.png) · [Before flyback](Carry-Before.png) · [After flyback](Carry-After.png)

## A minute in six parts

Start at the triangle above the hour fan. Read clockwise. Each completed arc is ten seconds. Add the bright strokes in the unfinished group. In the main still three arcs and four strokes give 34 seconds.

Both pointers travel from left to right on independent fans. The upper pointer takes one step each hour. The lower pointer advances once a minute, touches the right stop at the end of the hour and returns to zero. The 60 mark is a stop, never a displayed minute. Both pointers fly back when 12:59 rolls into 01:00. Their lengths vary to follow a circular scale from separate pivots.

Seven marks beside the date run from Monday at the top to Sunday at the bottom. The other small arc indicates the temperature between the day's low and high. The center gives the complete time in 12-hour format.

## Explore the movement

- **Live** uses local device time and date. The temperature and weather icon are samples.
- **Seconds** shows a group of strokes merging into an arc.
- **Minute** shows all six sectors clearing as the minute advances.
- **Flyback** shows the two pointers returning together. Drag the slider through the middle of the clip to inspect the motion.
- **AOD** removes moving seconds and minor hour divisions. It keeps the two pointers, minute graduations and digital time. The preview reads the ambient time once per displayed minute.

## Source

This is a concept rendered from code. The archive contains no APK or watch installation. The HTML uses a local clock in Live mode. The PNGs and movie use scripted data. No sensor, device power or hardware testing is implied.

Use Node.js 24 and npm. Video export also requires FFmpeg with libx264 on PATH. From the extracted Carry directory run the following commands.

```sh
npm install --prefix source
node source/test.cjs
mkdir -p build
cd build
node ../source/Carry.cjs --video
node ../source/Carry.cjs --frame 11.06
node ../source/preview.cjs
```

Omit `--video` for stills and SVGs only. Exports overwrite files of the same name in the working directory. Regenerate the HTML after changing the renderer. The two movie shots run at normal speed with a brief cut between them.

To generate a custom image, run this JavaScript from the project root. Use local seconds from midnight, weekday 0 for Monday through 6 for Sunday, and theme 0 for Glacier, 1 for Ivory or 2 for Mono.

```js
const {svg} = require('./source/Carry.cjs')
const state = {time: 10*3600 + 9*60 + 34, theme: 0, ambient: 0,
               day: 28, weekday: 0, low: -2, high: 8, temperature: 4}
require('node:fs').writeFileSync('custom.svg', svg(state, 480))
```

The test suite checks all 1,440 wall-clock minutes, samples the 720 distinct hour and minute positions in both display modes, checks within-minute AOD stability, and scans 900 animation frames for invalid coordinates.

## Credits

Carry uses the number outline cache, base drawing helpers and color family of the earlier Loupe study. Carry introduces the two independent sectors, a six-part seconds register and separate pivots. This is an independent concept with no affiliation to Google.

- [Google Sans Code](https://github.com/googlefonts/googlesans-code) © 2025 The Google Sans Code Project Authors. [SIL OFL 1.1](source/OFL-GoogleSansCode.txt).
- [Google Sans Flex](https://github.com/googlefonts/googlesans-flex) © 2015 The Google Sans Flex Authors. [SIL OFL 1.1](source/OFL.txt).
- The glyph cache is included. To recreate it install [FontTools](https://fonttools.readthedocs.io/) and run `python3 source/type.py GoogleSansFlex.ttf GoogleSansCode.ttf` with the two original variable fonts.
- [Sharp](https://sharp.pixelplumbing.com/) and [FFmpeg](https://ffmpeg.org/) are external rendering tools.
