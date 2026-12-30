# Overtone

[Interactive clock](Overtone.html) · [Motion study](Overtone.mp4) · [Design data](face.json)

| Violet | Azure | Crimson |
| --- | --- | --- |
| ![Violet](Overtone-Active.png) | ![Azure](Overtone-Azure.png) | ![Crimson](Overtone-Crimson.png) |
| ![Ambient](Overtone-AOD.png) | ![Ambient](Overtone-Azure-AOD.png) | ![Ambient](Overtone-Crimson-AOD.png) |

## A wave that carries the charge

The upper pair gives hours and the lower pair gives minutes. A small loop rides up the right edge as the battery fills. Compare [10%](Overtone-Low.png) and [100%](Overtone-Full.png). The height is a visual estimate. The surrounding ribbons move through a 60-second cycle without shifting the anchor. In ambient mode three fine curves keep the charge cue visible.

Open Overtone.html locally. Live follows your device clock and date. Real time and 10× play a two-minute sample. Drag the time slider to pause and inspect a frame. The battery control simulates charge in all modes. The silent film compresses a discharge and recharge into 15 seconds to demonstrate the mapping.

## Source

Run from the extracted project directory with Node.js 24 and npm. The final command uses an external FFmpeg installation with libx264.

```sh
npm install --prefix source
node source/test.cjs
node source/preview.cjs
node source/Overtone.cjs
node source/Overtone.cjs --video
```

The three export commands overwrite the corresponding HTML, stills and movie in the working directory. The HTML embeds the drawing code and date outlines. Rebuild it after renderer edits. The browser, stills and movie sample different numbers of curves for their output resolutions. Minor differences in blending are expected.

## Porting

Draw in a 480-unit square clipped to the inscribed circle. The input time is local seconds since midnight. Dates use uppercase Latin letters and digits. Battery b ranges from 0 to 1. The anchor sits at x = 345 + 28 sin(πb), y = 338 − 199b. The height varies linearly. The sideways displacement follows the circular edge.

The glyph array holds the custom digit paths. The waves function constructs six families of cubic Bézier curves and blends the samples with screen compositing. The ambient branch holds the phase at zero. On a constrained display, consider baking the ribbons at several charge levels and compositing the time independently. Verify frame cost and ambient brightness on hardware.

This archive is a design study. The browser uses a simulated battery. Wear OS integration, battery binding and on-device measurements remain separate work.

## Credits

Independent study using external visual references from earlier mobile display design. Original time digits and procedural wave artwork. The original study states that no reference assets are included. The offline player and export scaffolding build on the earlier Crosslight concept.

Date outlines use [Lato Regular](https://www.latofonts.com/), copyright 2010–2014 tyPoland Łukasz Dziedzic, under the [SIL Open Font License 1.1](source/OFL.txt). To rebuild the included cache, install FontTools and run `python3 source/type.py Lato_400Regular.ttf`. The Node.js renderer uses @napi-rs/canvas. FFmpeg encodes the movie.
