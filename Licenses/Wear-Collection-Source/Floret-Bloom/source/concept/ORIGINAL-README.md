# Floret

A twelve-shape analog watch face concept. Open Floret/Floret.html in a modern browser. It runs offline. Tap the face to advance one hour, drag the time control to inspect any minute, or select Live for local time. The palette and Always on switches work in every mode.

## Reading the dial

The dark hour hand sits inside a long petal. The light hand gives minutes. The small four-point spark follows the contour at the true angular bearing of the seconds. It briefly slips behind the minute hand. The number of petals repeats the hour, so the shape alone tells you roughly where you are in the day.

At each hour the new shape opens opposite the hour hand. After twelve, the outline contracts to one drop. The live transition takes 1.16 seconds. Ambient mode draws a still outline without seconds and updates once per minute.

## Contents

- Floret.png shows three daytime views and a matched ambient view.
- Floret-Hours.png presents the twelve silhouettes in order, from one to twelve.
- Floret-Active.png and Floret-AOD.png show 10:09 in Violet. Floret-Five.png and Floret-Seven.png show Peony and Mint. These four dial PNGs have transparent corners at 2400 px square.
- Floret.mp4 is a 15-second loop at 1080 × 1080 and 60 fps. It jumps between twelve readings and interpolates the hands along their shorter paths. Live mode runs at normal speed.
- face.json contains the catalogue description and design metadata.

## Source

The 480-unit vector study in source/studio.cjs drives the gallery, movie and player. Cubic outlines are sampled in polar coordinates. Morphing pairs corresponding petals on either side of the hour hand. A port could store twelve local outlines and rotate them with the hour hand. The continuous interpolation and spark in this player are a motion study. There is no APK or hardware validation in this package.

Use Node 22 or later in source/. Run npm install, then npm run build. Run npm run movie with FFmpeg and libx264 on PATH. The tests check the twelve peak counts, every minute of a day, transition bounds, ambient stability and a sample of movie frames.

Google Sans Flex, its OFL and the vector outlines are bundled. To rebuild the outlines, run npm run font with Python 3 and fonttools installed, then npm run build. The fetch-fonts.py helper verifies bundled files and can fetch missing entries from fonts.json using curl.

## Credits

Independent expressive design concept using external visual references. No endorsement or affiliation. Source and original artwork are under the MIT licence. See LICENSE for the shared player and earlier export utilities. Google Sans Flex, copyright 2015 The Google Sans Flex Authors, is distributed under SIL OFL 1.1. See source/fonts/OFL.txt and TRADEMARKS.md. Font terms also apply to letters.json and its embedded copy. Upstream is https://github.com/google/fonts/tree/main/ofl/googlesansflex. Node rendering uses @napi-rs/canvas (MIT). No external executable tools are included.

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
