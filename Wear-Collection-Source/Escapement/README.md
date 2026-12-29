# Escapement

A restrained, circular wandering-hour instrument. This is the native Watch Face Format 4 port of the approved V3 concept, not a prerendered animation. A round sage hour carriage progresses across a calibrated upper minute semicircle; its upright hour numeral and separate radial pointer move with native local time. The stable large HH:MM readout stays centered below. Date and moving seconds marker use their real native sources.

The original V3 artwork and C++ renderer are preserved in `source/concept/`. Its exact outline glyphs, measured ink bounds, palette and geometry are used; no unrelated typeface or visual simplification was introduced. In AOD, actual minute-stepped clock data drives the outline carriage and sparse scale. Seconds are omitted and the original centered time/date stay in place.

## Editor

- Sage (approved default), Steel, Monochrome.
- 24-hour (approved default), system format, 12-hour. 12-hour modes add a small AM/PM indicator; default V3 composition is unchanged.
- Native optional complication: EMPTY by default; compatible SHORT_TEXT, RANGED_VALUE, MONOCHROMATIC_IMAGE providers. Space in the fixed band between pivot and primary time is validated outside the hour carriage's sweep. Uses actual provider data and icons; no invented values. Optional provider hidden in AOD.

Resource-only package `studio.sysrv.quartet.escapement`, WFF4 / min & target API36. No executable code or extra Android permissions.

## Authoring and validation

Use the collection's pinned environment (C++17 compiler, Inkscape, Python 3 with Pillow; Node and NumPy for host QA). This face does not require downloading any additional font or artwork.

```sh
python generate-assets.py
python generate-assets.py --verify-only
# To intentionally edit the native authoring XML:
python source/generate.py --xml res/raw/watchface.xml
# Host-evaluate actual XML expressions and render source-equivalent fixtures:
python source/layout_test.py /tmp/escapement-previews
```

The local generator creates the native raster outline and picker resources from original vector path data and C++ source. Each PNG is dimension/hash-verified against `generated-assets.json`; outputs are not used as generator inputs. The CI source master intentionally omits generated assets and APKs.

Verification: official WFF4 validator, resource compilation, debug signing and ZIP alignment passed. Official memory evaluator: 7,806,992 B active, 810,000 B ambient. Host evaluation of 5,760 time-format/clock states matched the original optical layout formulas, and 14 active/AOD reference fixture comparisons had mean RGB delta ≤0.178/255. This is software proof, not a Wear OS device screenshot or physical-device test.

Original source GPL-3.0-or-later; Google Sans Flex-derived glyph outline data SIL OFL 1.1. See notices and licenses.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Escapement/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
