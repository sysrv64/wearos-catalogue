# Ink

Native, resource-only Watch Face Format port of the original Ink concept. The short red hour hand and long white minute hand show local time. Every 15 seconds, the red nib traces one of the four large handmade numerals, filling it during even minutes and erasing it during odd minutes.

The port reuses the original Bézier stroke geometry, its arc-length measurement (including the separate strokes of 12), optical dial scale, hand taper/outline, palette and minute-quantised outline-only AOD. No vendor artwork/font is embedded.

## Native behavior

- Active: the pen's original arc-length trajectory and fill/erase compositing are sampled at eight equally spaced states per second; native hour/minute rotations are calculated continuously. The maximum sampling age is <125 ms; stroke jumps do not interpolate across a pen lift.
- Ambient: static dim outlines, no animation or nib, and both hands change at minute boundaries. No second-frame work is required.
- Native palette editor: four authored palettes and five editable color roles. Ambient outline and pale minute hand are deliberately power-conscious fixed colors.
- The browser prototype's held minute scale is exposed instead as an optional native list setting; resource-only WFF cannot listen to arbitrary long-press gestures. The original default stays hidden.
- A small opt-in native complication near the upper right supports short text or monochromatic images. It defaults to empty and is hidden in ambient. Hands always retain the original drawing order and visibility priority.

## Rebuild

From this face's directory:

    npm ci --prefix source/concept
    python generate-assets.py
    python source/generate.py

The mask generator reconstructs all 1,451 exact cropped pixel resources from source; bounds and PNG pixel hashes are checked before installation. No font download, runtime Kotlin, vendor asset or animation video is needed. Native metadata and semantic scene contract are generated from the same source structure. See the catalogue build guide for verification scope.

Authoring: GPL-3.0-or-later. Historical supplied MIT concept and credits are retained in the collection's license directory. External build libraries retain their own terms.
