# Hopper

A reversible hourglass built into a pair of numbers. Read the left jaw as the 24-hour hour and the right jaw as minutes. Sixty balls transfer through the narrow throat, one each second. Gravity reverses on every minute boundary. The supply pile is grey, the transfer bead accent-colored, and the collected pile ivory.

The port preserves the original contact-constrained simulation from the supplied concept rather than inventing random movement. The calendar follows the supply side and fades at reversal. Ambient mode holds the downward layout at the current minute, with one filled dot per elapsed minute, one accent ring for the current minute, and hollow dots for future minutes. Four native five-role palettes preserve the visual hierarchy. A default-empty provider above the hour accepts short text, ranged value, or monochromatic image; it is hidden in AOD. No provider data is synthesized.

This is an installable **resource-only WFF4** face. There is no phone-side runtime, native executable, network dependency or physics simulation on the watch. Source generation uses the original offline C++17 solver and deterministic Canvas glyphs. Native time-driven bounded-error piecewise trajectories reproduce all 60 paths continuously at the renderer's available refresh rate. The underlying design sampled 48 times per second; actual watch refresh rates are device-controlled.

## Build from clean sources

Install Python 3 with NumPy and Pillow, a C++17 compiler, and Node 22+ with `@napi-rs/canvas` 0.1.100 (the face's source/concept npm lock is provided). From this face:

```sh
(cd source/concept && npm ci)
python3 generate-assets.py
python3 generate-assets.py --verify-only
```

The generator compiles the solver only into a temporary directory, verifies the byte-for-byte source motion cache against the original, produces masks and the WFF declarative scene, and checks all generated RGBA pixel and source-output hashes. Generated PNGs and motion cache are not editable source dependencies. The source C++ renderer, authoring scripts, and font-derived outlines are retained. The original font binary is not needed for the normal build; its pinned fetcher/type generator may rebuild the authored outlines if desired.

The original independent concept is included in `source/concept`. It draws on the earlier original Capstan and Raster studies for the custom numeral paths; external visual references were only design inspiration. The Doto outlines are derived from Doto (copyright 2024 The Doto Project Authors, SIL OFL 1.1). No vendor artwork is bundled. The WFF port and original Wearhyst additions are GPL-3.0-or-later, the original MIT license and third-party font terms remain preserved in the catalogue license notices.

Run the catalogue verification pipeline for current host results and limits. Physical wear-device testing remains required for animation cadence, energy consumption, and OEM render behavior.
