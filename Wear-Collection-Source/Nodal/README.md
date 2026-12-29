> Sources only. Build the face and generate its previews using the collection instructions.

# Nodal — native Wear OS implementation

Original C++ treats each hour as a 152,000-grain Bessel-mode particle shell; four separately rendered 16,100-grain glyphs follow the live clock. The warm tracer and particle rosette are generated directly by the original renderer. All 12 membrane-order assets, 10 digits and dim grain outlines are rendered with supersampling. True live hour, minute and seconds, both 12/24h. On hour rollover the original particle rosette appears while actual digits fade and recover.

## Runtime
A resource-only WFF version 4 face for API 36+, targeting Wear OS 6 and 7. It contains no DEX, service or desktop rendering code. Build and sign a local test APK using your own debug identity.

The watch uses deterministic sampled particle assets, not a general real-time particle solver. The field rotates with live seconds; on hour change a native fade/rosette approximates the complete C++ grain morph, preserving a readable live time. Ambient keeps the original sparse tone and outline geometry and does not animate the seconds.

## Build or modify
The canonical XML, original licensed glyph outlines, original Material Symbols SVGs and renderer code are included. Runtime PNG assets are generated and verified by the face-local CI entrypoint:
```sh
python3 generate-assets.py
```

Build using the included source/wff_project.py helper and an API 36 android.jar, Android build-tools, private Android debug keystore, and Google's WFF validator and memory evaluator JARs:
```sh
python source/wff_project.py audit .
python source/wff_project.py build . --tools "$BUILD_TOOLS" --android "$ANDROID_JAR" --key "$DEBUG_KEY" --out Nodal.apk --validator "$VALIDATOR_JAR" --memory "$MEMORY_JAR"
```
Remove any existing output APK before rebuilding. No private signing keys are included.

## Proofs
Generated proof PNGs are deterministic host compositions of the assets and time positions used by the WFF XML; they are not runtime watch screenshots. Physical-device rendering and exact animation cadence are unverified. Run the catalogue validation pipeline for host checks. Included original fonts' outlines are covered by the OFL in source/licenses/.

The per-layer C++ renderer is adapted from the original authored concept. See its preserved source credits.

## Native editor customization (1.2)
5 settings, 72 possible combinations. Existing restored design is the default; no original runtime artwork replaced.

- **Field colour**: Original spectrum (default), Ice blue, Amber.
- **Particle field**: Full field (default), Quiet field, Digits only.
- **Seconds tracer**: On (default), Off.
- **Hour change**: Particle rosette (default), Instant change.
- **Field motion**: Rotating (default), Stationary.

Field colour affects the particle shell only, preserving warm tracer and cream digits; field density also affects AOD. Stationary field does not halt the live digits or tracer. Hour-change toggle controls rosette and the brief opacity fade. The alternate tint PNGs approximate the native tint filter, not a physical watch screenshot.

## Native data complications (1.3)
Two optional provider slots: Upper data and Lower data. Both default to EMPTY; no data chips appear by default. Long-press the watch face and edit Complications to select an installed provider (weather, heart rate, watch battery, steps, app shortcut, depending on device/provider). Supports SHORT_TEXT, RANGED_VALUE, GOAL_PROGRESS, MONOCHROMATIC_IMAGE and EMPTY. Provider-supplied text and icon are rendered dynamically; provider title or units are not guessed. Ranged/goal values fall back to the actual numeric value if provider text is absent. AOD uses amber low-ink cards; a provider ambient icon is preferred, then regular icon, then generic Material Symbols monitoring. The fallback icon and optional fixture icon sources are Apache-2.0, notices in source/licenses and res/raw. Font is SYNC_TO_DEVICE, with autosizing and ellipsis. Existing color and effect settings remain unchanged. The data fixture PNGs are labelled simulated examples, not measured readings or hardware captures.

## CI-generated runtime resources
This source checkout deliberately omits reproducible PNGs. Run python3 generate-assets.py (works from any current directory) before packaging. It generates only this face from original authored C++/vector input in a temporary copy, verifies each image against generated-assets.json (size and SHA-256 of decoded RGBA), and publishes only matching resources. --verify-only verifies without writing. Canonical WFF XML, manifests and editor settings are never rewritten. Requires Debian 13 x86_64, GNU C++ 14.2.0, Inkscape 1.4 (e7c3feb100), Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0. Baseline exact regeneration tested with GLIBC 2.41. Original font outlines, icon SVGs, notices and renderer sources are retained.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Nodal/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
