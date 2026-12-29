> Sources only. Build the face and generate its previews using the collection instructions.

# Flux — native Wear OS implementation

Original C++ signed-distance merges and reflected-light normals now produce real rounded oil hour/minute ridges, shadowed specular beads, authentic golden palette gradients, and 72 pooled angle variants with the original merged hands. The nearest 5-degree centre is rotated by the actual hour angle and softly composited across independently live hands. This restores the single ferrofluid silhouette, including dark AOD. Native minute rollover animates accumulated beads inward. Four original palettes retained.

## Runtime
A resource-only WFF version 4 face for API 36+, targeting Wear OS 6 and 7. It contains no DEX, service or desktop rendering code. Build and sign a local test APK using your own debug identity.

The live watch rotates reusable hand surfaces, so reflections rotate with a layer. A bounded 5-degree centre-angle table approximates the original fully coupled 60fps simulated fluid; no runtime C++ or baked clock time. Neither exact hardware cadence nor physical watch rendering was measured. AOD is static except for live hour/minute changes.

## Build or modify
The canonical XML, original licensed glyph outlines, original Material Symbols SVGs and renderer code are included. Runtime PNG assets are generated and verified by the face-local CI entrypoint:
```sh
python3 generate-assets.py
```

Build using the included source/wff_project.py helper and an API 36 android.jar, Android build-tools, private Android debug keystore, and Google's WFF validator and memory evaluator JARs:
```sh
python source/wff_project.py audit .
python source/wff_project.py build . --tools "$BUILD_TOOLS" --android "$ANDROID_JAR" --key "$DEBUG_KEY" --out Flux.apk --validator "$VALIDATOR_JAR" --memory "$MEMORY_JAR"
```
Remove any existing output APK before rebuilding. No private signing keys are included.

## Proofs
Generated proof PNGs are deterministic host compositions of the assets and time positions used by the WFF XML; they are not runtime watch screenshots. Physical-device rendering and exact animation cadence are unverified. Run the catalogue validation pipeline for host checks. Included original fonts' outlines are covered by the OFL in source/licenses/.

The per-layer C++ renderer is adapted from the original authored concept. See its preserved source credits.

## Native editor customization (1.2)
4 settings, 48 possible combinations. Existing restored design is the default; no original runtime artwork replaced.

- **Palette**: Saffron (default), Vermilion, Ivory, Lime.
- **Seconds display**: Accumulating beads (default), Leading bead only, Hidden.
- **Minute rollover**: Inward flow (default), Fade in place.
- **Always-on brightness**: Original amber (default), Muted amber. Both options have authentic small AOD thumbnails; normal active preview stays unchanged because the setting is only for actual dimmed mode.

The seconds display offers a leading bead without the accumulation trail, or hides seconds. Minute rollover affects the accumulation trail only: flow moves beads inward, fade-in-place keeps them at the perimeter. Ambient brightness changes AOD only.

## Native data complications (1.3)
Two optional provider slots: Upper-right data and Lower-left data. Both default to EMPTY; no data chips appear by default. Long-press the watch face and edit Complications to select an installed provider (weather, heart rate, watch battery, steps, app shortcut, depending on device/provider). Supports SHORT_TEXT, RANGED_VALUE, GOAL_PROGRESS, MONOCHROMATIC_IMAGE and EMPTY. Provider-supplied text and icon are rendered dynamically; provider title or units are not guessed. Ranged/goal values fall back to the actual numeric value if provider text is absent. AOD uses amber low-ink cards; a provider ambient icon is preferred, then regular icon, then generic Material Symbols monitoring. The fallback icon and optional fixture icon sources are Apache-2.0, notices in source/licenses and res/raw. Font is SYNC_TO_DEVICE, with autosizing and ellipsis. Existing color and effect settings remain unchanged. The data fixture PNGs are labelled simulated examples, not measured readings or hardware captures.

## CI-generated runtime resources
This source checkout deliberately omits reproducible PNGs. Run python3 generate-assets.py (works from any current directory) before packaging. It generates only this face from original authored C++/vector input in a temporary copy, verifies each image against generated-assets.json (size and SHA-256 of decoded RGBA), and publishes only matching resources. --verify-only verifies without writing. Canonical WFF XML, manifests and editor settings are never rewritten. Requires Debian 13 x86_64, GNU C++ 14.2.0, Inkscape 1.4 (e7c3feb100), Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0. Baseline exact regeneration tested with GLIBC 2.41. Original font outlines, icon SVGs, notices and renderer sources are retained.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Flux/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
