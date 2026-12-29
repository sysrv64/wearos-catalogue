# HighPass — original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive: HighPass-Concept.zip. Our native port and original authored face resources are GPL-3.0-or-later. Historical MIT and OFL notices retained. The supplied concept README follows verbatim.

# High Pass
An independent analog watch study for a round display. Open **HighPass/HighPass.html** offline. Select Live for system time, Demo for the accelerated crossing or Always on for the ambient proof. Scrub the slider to set a time. Hold the dial or use Space while focused to reveal the seconds beneath the hands.

## Reading the ridge

The dot moves left to right during even minutes and returns on odd minutes. The seven beads include the two endpoints and the summit. Each gap takes ten seconds. The profile uses horizontal distance per half-minute, so the dot travels faster on steep slopes. At each end the dot remains in place through the reversal while the previous trail fades over 800 ms. The register at six gives seconds and direction. The hands can pass over the register just like on an analog chronograph. The marker itself always draws last.

This is a design prototype. The static engravings, shadows, atmospheric perspective and relief are original. No GPS, health, weather or altitude data is used. The silhouette is a fictional mountain. The demo compresses 60.5 seconds into 15 seconds. Normal mode uses the browser's local time. The ambient proof drops sub-minute motion, textures, register and route colour. Hardware power use has not been measured. No APK or WFF package is included.

## Rebuild

Use Node 20+ with npm. FFmpeg with libx264 is required for video. Run these commands in the source directory.

    npm install
    npm run build
    npm run movies

The build runs the tests and regenerates both 2400 px PNGs and the standalone preview using the bundled relief and lettering. Video export uses four workers and produces a silent 1080 x 1080 H.264 at 60 fps.

- **terrain.cpp** generates a height field across multiple peaks, uses domain-warped ridged noise and shades the projected slopes with a directional horizon shadow. The skyline is extracted from the same depth sweep, smoothed and exported to route.json. To regenerate the two texture sizes and route, run `sh terrain.sh` with C++17 and FFmpeg with WebP support before rebuilding. The offline preview embeds the smaller WebP. The stills and movie use the PNG.
- **studio.cjs** uses 480 logical units. The `walker` function maps seconds since midnight to the sampled ridge. The renderer builds the static dial once at each size and draws the marker after both hands. For a device port, export a static plate and isolate the hands, trail masks and 120 marker positions. The path can be interpolated at the target frame rate. Use minute-aligned time in ambient mode.
- **type.py** regenerates the portable Inter outlines with Python and fontTools. Running `python3 fetch-fonts.py` checks the bundled fonts and retrieves any missing file using curl with SHA-256 verification against fonts.json. The standard build requires no font download.
- **test.cjs** checks every reversal in 24 hours and every frame in a two-minute 60 Hz crossing. It also compares rendered frames for the active and ambient modes. Measurements printed are geometric coverage, not estimates of battery life.

## Credits

Original dial, terrain, custom numeral 12 and code under MIT. Shared Canvas and export helpers adapted from Overlap and Lustre under MIT. Inter is copyright 2020 The Inter Project Authors and distributed under SIL OFL 1.1 in source/fonts. The same licence covers the embedded Inter glyph paths. Build dependencies include @napi-rs/canvas, FFmpeg and optionally fontTools. Their binaries are not bundled.

Visual references include the [Watch 3](https://www.01smartlife.it/oneplus-watch-3-migliora-lautonomia-e-il-monitoraggio-del-benessere/) and [Watch 4](https://www.oneplus.com/ru/oneplus-watch-4). The product names belong to their respective owners. No brand marks, stock watch-face artwork or proprietary fonts are included. This independent project has no affiliation with OnePlus.


## Native port attribution

# High Pass — original concept credits

Source: HighPass-Concept.zip. Historical authoring attribution retained verbatim. Native port and original authored resources are GPL-3.0-or-later; supplied MIT notice and Inter OFL retain their terms.

## Original credits


Original dial, terrain, custom numeral 12 and code under MIT. Shared Canvas and export helpers adapted from Overlap and Lustre under MIT. Inter is copyright 2020 The Inter Project Authors and distributed under SIL OFL 1.1 in source/fonts. The same licence covers the embedded Inter glyph paths. Build dependencies include @napi-rs/canvas, FFmpeg and optionally fontTools. Their binaries are not bundled.

Visual references include the [Watch 3](https://www.01smartlife.it/oneplus-watch-3-migliora-lautonomia-e-il-monitoraggio-del-benessere/) and [Watch 4](https://www.oneplus.com/ru/oneplus-watch-4). The product names belong to their respective owners. No brand marks, stock watch-face artwork or proprietary fonts are included. This independent project has no affiliation with OnePlus.
