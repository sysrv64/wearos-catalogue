# Hopper

A reversible hourglass built into a pair of numbers. The empty area between two jaws forms the entire mechanism. Independent watch face study with an independent industrial design, with original artwork and no vendor assets.

## Start

Open Hopper/Hopper.html offline. Demo plays the film sequence, Live follows local time, Flip loops across a polarity change and Pause lets you seek by time of day. Tap the dial or the AOD button to switch modes. Reduced motion opens paused.

Hopper/ also contains face.json, transparent-corner PNGs at 2400 × 2400 and a silent 1080 × 1080 MP4 at 48 fps. The movie advances at real time on either side of the reversal and accelerates in the middle to show the transfer. The stills use Tuesday 29 December 2026 at 10:24:27.48.

## The mechanism

In active mode, 60 balls start in one chamber. One is metered through the central channel each second. A grey ball turns orange while crossing the narrow gap. It pauses there to punctuate the time and turns ivory on release. In even minutes it travels down, in odd minutes up. The date stays on the supply side and fades while the pile moves through its position.

In ambient mode, each completed minute of the hour gives one solid dot in the lower chamber. The orange ring is the current minute. Each future minute is hollow. The 10:24 still has 24 solid dots, one ring and 35 hollow dots. The date stays above the dial. Render once per minute.

## Build

The precomputed motion table and extracted outlines ship with the source. Node.js 22+ and npm are sufficient to render stills and build the offline player. For video install FFmpeg with libx264.

```sh
cd source
npm install
npm run build
npm run movies
```

To rebuild the motion cache on Linux or macOS, run from source with a C++17 compiler.

```sh
c++ -std=c++17 -O3 motion.cpp -o simulate
./simulate > motion.bin
npm test
npm run build
```

To restore Doto and recalculate the outlines, use Python 3, curl and fontTools. The type builder automatically fetches missing assets and checks the hashes in fonts.json. Use the force option to redownload. An unexpected upstream change requires manual review of the asset and its licence.

```sh
python3 -m pip install fonttools
python3 fetch-fonts.py --force
python3 type.py
npm run build
```

## Porting notes

- studio.cjs contains the common Canvas renderer and the custom numeral paths. Coordinates are in a 480-unit square centred at (240, 240). Supply seconds since local midnight, abbreviated English weekday, day of month and ambient in [0, 1]. Use the time-lapse function only in a demo.
- motion.cpp computes contact constraints at 192 steps per second. Motion through the narrow gate is guided, with a controlled pause and an alternating lateral release impulse. A minimum-cost assignment reconciles the two settled piles at the repeat boundary. Particle IDs can change at reversal. The beads are visually interchangeable.
- motion.bin stores 2,880 frames of 60 interleaved signed little-endian int16 x/y pairs relative to the centre. Divide by 64 for design units. Read two adjacent frames and linearly interpolate. Negate y on odd minutes. The cache occupies 691,200 bytes and the player embeds it directly.
- For AOD read the downward state at minute + 0.48 seconds into the table. Render reduced marks without any continuous movement. The display layers fade separately to avoid showing two dates when gravity points up.
- test.cjs samples one simulation cycle at 96 Hz, checks clearance and containment, counts all 60 AOD states and tests ambient stability. The hero images at 240 px have a mean RGB level of 27.57% active and 2.75% ambient inside the circle. These are pixel statistics only. The HTML player was tested in Chromium. Power, performance and compatibility on a physical watch have not been measured. This archive contains a concept and no installable APK.

## Credits

The simulation, design and renderer are provided under the included MIT licence. The large custom vector figures and player utilities build upon the earlier Capstan and Raster studies with revised spacing. The bitmap-inspired date uses [Doto](https://github.com/oliverlalan/Doto), copyright 2024 The Doto Project Authors, under SIL OFL 1.1. Its variable axes are ROND 100 and wght 850. Retain source/fonts/doto-OFL.txt with the font and the derived outlines. The HTML includes the licence text.

Build tools include [Canvas for Node](https://github.com/Brooooooklyn/canvas), [fontTools](https://github.com/fonttools/fonttools) and [FFmpeg](https://ffmpeg.org/). Their binaries are not bundled.
