# Pluck

A native original analog watch face in the Wearhyst collection. Every passing
second the plectrum loads and releases a flexible reed. Six waves of different
reed lengths surround two hands. The short hour fork opens to expose the long
minute pointer whenever the two meet. Read the hour along its bisector. The
calendar selects the first clear of four positions.

## Native port

The WFF4/5 scene uses four editable, native color palettes and an optional
default-empty data provider (short text, ranged value or monochromatic image),
shown only when the upper-left interior is clear of the hands and calendar.
The choice is designed to leave the original dial untouched by default.

Sixty angular positions remain fixed while the seven currently loaded,
oscillating or glowing reeds use live analytic geometry. Four older glowing
reeds are straight; the three potentially bent reeds use a six-segment
closed-form approximation of the original inextensible cantilever, with
independent length-dependent frequency, exponential damping, release timing
and five-second glow. The source contract verifies actual visible line
coordinates and bounds half/tip error against the retained 16-segment source
model to 0.05 design pixels. The plectrum nose uses 57 exact path samples
with at most 0.125 design unit quantization; its rotation follows seconds and
milliseconds. Hour and minute transformations, fork aperture and calendar
sector margins update from real local time at one-second cadence. The AOD draws all 60 shorter marks and outlined
hands, retains the calendaring and fork opening, and has no seconds display.
Its hand state is evaluated at the beginning of each minute.

The browser master also permits touching the rim to generate an arbitrary visual
impulse. That optional study-only gesture is not reproduced by resource-only
WFF. No fixed device frame rate is promised. WFF2/3 lack the references required
by the native scene, so those profiles must be marked unavailable rather than
silently changing its behavior. No runtime/physical watch test is implied by host
validation.

## Reproduce

```sh
cd source/concept
npm ci
node test.cjs
node contract-fixtures.cjs ../verity-contract.xml
cd ../..
python3 source/generate.py
python3 generate-assets.py
python3 generate-assets.py --verify-only
```

Dependencies are Node.js (the locked @napi-rs/canvas 0.1.100), Python 3 and Pillow.
Source artwork outlines are cached; no TTF is committed. To rebuild those
outlines, run `python3 fetch-fonts.py` and `python3 type.py` inside
`source/concept` (fontTools required). Font downloads are SHA-256 pinned. Original
study files are retained for reproducibility, not installed on the watch. The
original PNGs and MP4 are intentionally outside the source package.

## License and provenance

Native Pluck WFF port, source generator and derived artwork of this face
are GPL-3.0-or-later. The supplied upstream study was MIT; its original notice
and credits are retained under `source/concept/` (or the catalogue's consolidated
license directory if notices are archived). The cached Doto outlines remain
SIL OFL 1.1, copyright 2024 The Doto Project Authors. Original lettering
coordinates are retained. The independent original study is inspired by
Independent design study; no branded or proprietary reference artwork is used.
