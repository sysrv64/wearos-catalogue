> Sources only. Build the face and generate its previews using the collection instructions.

# Shear — Wear OS port

Native Watch Face Format 4 resource-only face for API 36 / Wear OS 6+. This is a port of the supplied composition, not a redesigned watch face.

## Reading and motion

The upright Google Sans Flex hour retains the original weight 780, cap height 195, width limit 246 and optical cut alignment. Two independently masked draw groups clip the original numeral at the live minute angle. The halves shift parallel to the 15-unit slit, with the original 7-unit opposing displacement. The red point moves along the original −213 to +146 rail using the native fractional seconds source. The 380 ms smoothstep minute transition rotates six degrees and reconverges the two halves before sliding them apart, cross-fading old/new upright minute glyphs and the hour on hour change. The clock is intentionally 12-hour, as the supplied renderer.

AOD uses the original 245-weight outlines, 13-unit slit, original red/neutral static rail and no seconds point or sub-minute expressions. WFF4 Variant performs the device's native eased transition between the exact thick and fine endpoint masks. It does not interpolate arbitrary path control points as the original HTML/SVG renderer does. A physical display's transition duration, frame cadence and mask composition need verification on hardware.

## Edit on the watch

* Signal, Paper, Mono: all three exact original palettes, with black AOD even in Paper.
* Adaptive upper data: an actual WFF4 provider slot, default Empty. Native SHORT_TEXT, RANGED_VALUE, GOAL_PROGRESS, MONOCHROMATIC_IMAGE. Select a compatible weather, battery, steps, health, calendar or other installed provider using the watch editor. Text and icons are the provider's, not sampled fixture values. Text uses the synchronized system font with autosizing, an optional provider title or neutral licensed monitoring icon; range/goal values retain their units from the provider. Numeric fallback has no assumed units.
* To avoid blocking the rotating minute tip or rail, the optional capsule uses whichever of the two upper corners is farther from the cut. The one native editor/tap region spans the upper band; the visible capsule occupies just one side. Empty draws nothing.

Actual provider availability, user permissions, taps and editor behavior are not tested on a physical watch. The displayed complication proof values are synthetic.

## Generate runtime assets (required before building)

The source-only tree omits the generated PNGs listed in `generated-assets.json`. On Debian 13 (trixie/x86-64):

```sh
apt-get update
apt-get install -y --no-install-recommends python3 python3-pil librsvg2-2 libcairo2 libglib2.0-0t64 tzdata
python3 generate-assets.py
python3 generate-assets.py --check
```

The entrypoint resolves its own directory, so it also works when called by an absolute path from another working directory. It uses only this face's existing source geometry, stages output and checks each exact decoded RGBA checksum/dimension before installing a file; it never rewrites the WFF XML, editor configuration, Android manifest, QA proofs or source art. The proven environment is Debian 13 x86-64, Python 3.12.16, librsvg 2.60.0, Cairo 1.18.4, GLib 2.84.4 and Pillow 13.0.0. Other dependency versions are accepted only when the manifest's pixel checks pass. The outline JSON and original Material Symbols SVGs are the retained input sources, not pre-rendered bitmaps. Full concept/proof regeneration is separate from this CI asset-only command.

## Build and regenerate

Python 3.10+, librsvg-2, libcairo, and Pillow + DejaVu Sans are required for the source-derived geometry and fixture proofs. The watch itself has no DEX, permissions, networking or external dependencies.

```sh
python3 source/generate.py
python3 source/check.py
python3 generate-assets.py
python3 build.py build . --tools "$BUILD_TOOLS" --android "$ANDROID_JAR"   --key "$DEBUG_KEY" --validator "$VALIDATOR_JAR" --memory "$MEMORY_JAR"   --out build/Shear.apk
```

The comparison checker additionally uses Node.js to call the unchanged original renderer's SVG export; it does not need Sharp for the SVG path. To independently rerender the original prototype, use `npm install --prefix source` and `node source/test.cjs`. The supplied original concept code remains in source/Shear.cjs, its outline cache in source/letters.json, and the original extractor/test files in source. The runtime bitmap masks are generated from these exact outlines, not from screenshots. See NOTICE.txt and the included SIL OFL and Apache license files. A debug APK is not a store-release signing artifact.

## Verification

Run the face-local source checks to generate the QA results and previews. All preview images are source-derived host renders, never claimed as watch screenshots.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Shear/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
