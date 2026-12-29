# Turnpoint

A watch face for an out-and-back walk with a deadline. The solid hand tells the time. The hollow hand shows when you would arrive home if you turned around now. Both use the same rotating minute scale. Their angle is the time needed to walk back, at six degrees per minute.

| Outbound | Time to turn | Returning | Home |
| --- | --- | --- | --- |
| ![Out](Turnpoint-Active.png) | ![Turn](Turnpoint-Turn.png) | ![Back](Turnpoint-Return.png) | ![Home](Turnpoint-Home.png) |

[Motion](Turnpoint.mp4) · [Ambient](Turnpoint-AOD.png) · [Mono](Turnpoint-Mono.png) · [Ivory](Turnpoint-Ivory.png)

## Read the example

The walk starts at 09:29 and the deadline is 10:15. At 09:49 the walker is 20 minutes from home. Turning now would mean arriving at 10:09. Each extra minute outbound costs another minute coming back. Half of the six-minute margin is available to keep walking. The U-turn badge therefore reads 03:00.

The rim counts backward from the deadline flag. At the solid hand it gives 26 minutes until the deadline. At the hollow hand it gives six minutes of spare time. The brighter inner numbers give wall-clock minutes. A narrow arc between the forecast and the flag shrinks as the deadline approaches.

At 09:52 the hollow hand reaches the flag and the cue reads TURN. Once the return begins the house shows the fixed arrival estimate and the navigation arrow counts down to arrival. As the gap closes the two labels move to the sides. The preview accelerates the journey and shows whole minutes for the fast return. Ambient mode samples once per minute.

## Assumptions

This design study uses simulated time, pulse and battery values. It assumes the same route and pace in both directions, with no stops. Its single revolution supports planned trips of up to 60 minutes. It has no GPS, routing, live sensors, alarms, or installable watch package. A real trip needs a margin for delays.

## Reproduce and edit

Use Node.js 24 and npm. The optional 1080 x 1080 silent film needs FFmpeg with libx264 on PATH. Run from the extracted Turnpoint directory.

```sh
npm install --prefix source
node source/test.cjs
mkdir -p build
cd build
node ../source/Turnpoint.cjs --video
node ../source/Turnpoint.cjs --frame 6.5
```

Omit `--video` to export only still images. Files are written to the current directory, replacing outputs of the same name. The two SVGs contain paths and need no installed fonts.

To render a different walk, run the following JavaScript from the package root. Use seconds on a continuous timeline. Times after midnight can exceed 86400. Omit `turned` to infer a turn at the midpoint, or specify an earlier turn. Theme indices are 0 for Glacier, 1 for Ivory and 2 for Mono.

```js
const {svg} = require('./source/Turnpoint.cjs')
const plan = {start: 36000, by: 39000, turned: 37320}
const dial = svg({time: 37200, plan, theme: 2, ambient: 0, heartRate: 89, charge: 75}, 480)
require('node:fs').writeFileSync('example.svg', dial)
```

The tests check hand positions against the rotating chapter, the deadline, early returns and a midnight crossing. They sample all 47 minute positions of the demo in active and ambient modes and check the numeric validity of 900 frames. No physical watch or battery testing was performed.

## Credits

Turnpoint carries over the palette, icons, glyph cache and rendering helpers of the Loupe study. Its trip model, moving scale and symmetric hand layout are specific to this concept. Independent design, unaffiliated with Google.

- [Google Sans Code](https://github.com/googlefonts/googlesans-code) © 2025 The Google Sans Code Project Authors. [SIL OFL 1.1](source/OFL-GoogleSansCode.txt).
- [Google Sans Flex](https://github.com/googlefonts/googlesans-flex) © 2015 The Google Sans Flex Authors. [SIL OFL 1.1](source/OFL.txt).
- To rebuild the included outlines, install [FontTools](https://fonttools.readthedocs.io/) and run `python3 source/type.py GoogleSansFlex.ttf GoogleSansCode.ttf` with the original variable font files.
- Rendering dependencies include [Sharp](https://sharp.pixelplumbing.com/) and [FFmpeg](https://ffmpeg.org/).
