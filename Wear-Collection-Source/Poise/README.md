# Poise

Four digits share a fixed ink allocation for every minute. Hours surrender
weight to minutes; their heights meet at thirty seconds. The current minute
returns to its initial proportions during the next 550 ms. The tiny moving
divider shows seconds. The hour-row numeral 1 is the accent color.

A native resource-only WFF4 watch face, 24-hour local time, with four editable
palettes, an optional balanced still mode, and a default-empty unobtrusive
top provider slot supporting short text, ranged value, or a monochromatic icon.
The original empty dial is the default. The ambient state contains only the
balanced outlined numerals; seconds, echoes, divider and provider are hidden.

## Native implementation

A face-specific generator creates **Poise Drawn**, a renamed derivative font
from the original supplied normalized Inter curves. It contains 1,610
TrueType glyphs: active fill, two contour widths, and the ambient contour.
Native WFF chooses the corresponding glyph using live digit/weight selection
through `subText()`, shapes it with the source's row position and size
equations, and uses independent native color roles. There are no frame atlases,
static clock screenshots or runtime program dependencies on the watch.

The active master axis is sampled at quarter-master intervals and ambient
at half-master intervals. The closest filled area is selected with a balanced decision tree. Its index
and actual area are selected directly from the same thresholds, rather than
expanding the index lookup a second time for every possible area. The width
compensation cancels its common unit algebraically, preserving the original
target ink area. Then each row width receives a small compensation so ideal filled vector area equals the
source's target exactly. At 30 seconds both rows still have equal prescribed
height. The original vector outlines and front/echo stroke curves are preserved
in the generated font; minor width differences and antialiasing are expected.
AOD uses its separate mode-specific reference bank, without seconds-driven
geometry. Refresh cadence is controlled by Wear OS, not an advertised fixed FPS.
The browser-only drag-to-scrub control is not reproduced.

This reference-heavy scene uses WFF4 capabilities. WFF5 can retain the same
resource-only XML. WFF2/3 require exact FastWWF lowering to be available; if
the guarded lowering rejects the reference expansion, declare them unavailable
rather than silently changing the design.

## Build

Use Python 3 with Pillow and fontTools 4.61.1 and Node.js 20+ with the pinned
`@napi-rs/canvas` 0.1.100. The original Inter master outline data are supplied;
the original font binary is not needed for normal regeneration.

```sh
(cd source/concept && npm ci)
python3 generate-assets.py
python3 generate-assets.py --verify-only
node source/concept/test.cjs
node source/concept/native-test.cjs
node source/concept/motion-reference-test.cjs
```

The entrypoint regenerates the font, WFF XML, semantic contract and independent
source-derived native font previews. It verifies exact font/source hashes and
the picker PNG's RGBA digest. The authored XML and contract remain included;
the generated TTF and images are CI build outputs. The motion reference test
evaluates the actual authored XML and compares every minute of a full day,
including subsecond reset boundaries, steady time, balanced mode, and AOD,
against the retained source model.

## Licensing

The original independent concept, its source and design reference attribution
remain under the original MIT notice. Original native Wearhyst port code,
layout, configuration and authored resources are GPL-3.0-or-later. The
derived Poise Drawn font and its supplied master glyph data retain the
original Inter Project Authors' SIL OFL 1.1 license. It is renamed and is
not redistributed as Inter. The original study reports no reference stock asset or branding included.

Run the catalogue verification pipeline for current host results and limits.
