# High Pass — native watch face
A fictional alpine ridge is a seconds scale. It retains the original procedural C++ terrain, silver-green engraved dial, faceted hands, two-tone twelve, and seconds register. The marker travels left-to-right in even minutes and right-to-left in odd minutes. At the summit, 30 seconds have elapsed. The previous trace fades over 800 ms after the minute boundary. The face uses only device-local time; there is no fictional GPS, elevation or health reading.

The native resource-only WFF4 scene separates the dial, source-derived trail, hands, register, pivot, and marker. A 120-step binary interval tree selects at most seven distinct trail spans, rather than storing full-dial animation frames. The moving marker uses exact horizontal distance and a half-second piecewise-linear interpolation of the original skyline. Exhaustive validation bounds that error to under 0.5 logical pixel; the fractional trail remainder is hidden beneath the opaque marker. Hands use 3x rendered source layers and continuous native angles. The AOD reproduces the original engraved ridge, thin minute-updated hands, and numeral; subminute motion is hidden.

The route accent is a real three-role ColorConfiguration: original, amber, and ice. It changes the route foreground, dark route edge, beads, marker, and direction arrow. It does not recolor the authored emerald metal or red numeral. Optional native Wear OS complication slot 101 replaces the summit label when a user chooses an actual text or monochrome provider; empty by default preserves the original dial. The browser preview's hold-to-reveal gesture cannot be expressed with the native resource-only format, and is not faked here.

## Reproduction
From this face directory, install the pinned `@napi-rs/canvas` 0.1.100 dependency using `npm ci --prefix source/concept`. With C++17, Python 3 and Pillow, run:
```sh
python3 generate-assets.py
python3 generate-assets.py --verify-only
python3 source/runtime_test.py
```
The generator compiles the preserved C++ original in a disposable directory and checks the regenerated skyline against the concept route. The original Inter outlines are already source data; no font binary is needed for native generation. The C++ raw RGB terrain is converted with Pillow before the source-derived Canvas layers are extracted. All generated RGBA hashes and canonical WFF geometry are verified. Preview PNGs are generated from native layers; they are not watch screenshots. The pinned font descriptor and original concept tooling remain for independent rebuilding of the historical design study.

## Licensing
Native definitions, port code and authored resources: GPL-3.0-or-later. Historical supplied concept MIT and Inter SIL OFL-1.1 remain intact. See separate licenses and original references. The original study reports no reference stock assets or brand marks included.
