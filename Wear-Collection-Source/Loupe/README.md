> Sources only. Build the face and generate its previews using the collection instructions.

# Loupe — live Wear OS watch face
Runtime-focused revision 2. Original geometry, upright hour/minute lenses at radii 126/183, exact jumping hour, source 360ms movement and counter-rotating seconds drum. Four movable native built-in instruments use the source sector solver, cyclic fit and transient clearance limits. Default Glacier plus Ivory and Mono editor palettes.

## Live data and customization
Four instrument editor choices independently select Weather, Battery, Date, Heart rate, Steps or None. Weather uses actual Wear OS weather availability and current preferred temperature unit; daily low/high only when valid. Unavailable or error weather and missing HR display --. Battery and step sensors retain actual values. Heart rate progress has documented 0–120 bpm display scale, clamped only for graphics (not a health interpretation). The user-selectable native provider slot at the bottom is EMPTY by default and accepts SHORT_TEXT, RANGED_VALUE and MONOCHROMATIC_IMAGE; actual source icon when supplied, system font for arbitrary provider text. WFF4 cannot move native complication hit bounds; moving built-in instruments use editor lists and are not independent tap-to-configure provider slots. Optional provider overlays a few outer drum marks but remains outside lens sweep. AOD omits seconds/optional provider and retains compact low-ink instruments.

## Rebuild
Python 3 + FontTools + Inkscape + Node.js + ImageMagick. No SDK or debug key distributed.
`python3 source/fonts.py .`
`python3 source/generate.py .`
`node source/preview.cjs .`
`cp previews/active.png res/drawable-nodpi/preview.png`
Use supplied shared WFF helper with Android API 36 SDK to build/sign.
All font glyph outlines derive from the original Google Sans Code/Flex outline table; OFL notices included. Native geometry icons from original source; generic monitoring/walk assets from Apache 2.0 Material Symbols.

## Runtime-focused revision 2

The GW7 failure was reported on Wear OS 6 at 16:33. No device logs are available, so the precise renderer failure remains unconfirmed. The previous WFF4 built thousands of redundant render nodes and used visible, full-size black Line geometry to store reference calculations, including squared costs far outside the dial. It also placed 480×480 gauge arcs inside 76×76 groups. These are concrete avoidable runtime risks.

The new source uses one shared palette-render tree, typed WFF4 color transforms and palette-independent vector masks. It batches disjoint chapter ticks and second-register dots by color, preserving each native alpha curve. Four instrument positions use a precomputed per-minute cyclic assignment and wide eligibility, with exact native interpolation, ray and pairwise collision clamps. The reference carriers are tiny, bounded transformable PartDraws, separated into resting and interactive groups. Heart-rate data may be Float or String depending on device, so explicitly convert using clamp before comparisons and division; invalid/zero weather and step denominators are guarded. The optional provider image uses documented direct Image resource binding.

The three original palette presets remain selectable on the native watch editor. WFF ColorConfiguration supports at most five colors per option, but Loupe has fourteen exact palette roles, including muted AOD mixes. Arbitrary phone recoloring would be incomplete, so it must not be advertised for this face. No no-op settings are added. Palette, seconds and every instrument option have actual scene effects.

Data-only downgrade profile retired: the optimized batched alpha/color transforms are native WFF4; WFF2/3 unavailable rather than silently lose design or generate a multi-megabyte expanded XML. WFF5 consumes the same compatible source.

## Verification
Run `python3 source/layout_test.py` for independent collision proof and `python3 source/runtime_test.py` to evaluate actual emitted native reference expressions. Validate XML using Google WFF4/5 validator. A device retest (active, AOD and editor) is still required; no host preview is an installed-watch screenshot.

## Clean asset generation

The committed source omits manifest-listed generated resources. Run `python3 generate-assets.py` from this folder (or invoke the script by absolute path from any cwd) before packaging. The entrypoint stages original source code in a temporary directory, renders assets, checks exact decoded RGBA hashes and dimensions or binary SHA-256 for fonts, and installs only verified assets. It never rewrites the final WFF XML, settings strings, or editor data. `python3 generate-assets.py --verify-only` verifies the installed assets. See the collection CI for the pinned environment.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Loupe/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
