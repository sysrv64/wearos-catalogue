# Carry

A native, resource-only Watch Face Format port of the approved Carry concept.
Two independent 12-hour and 60-minute retrograde sectors share the digital
HH:MM readout. Each completed ten-second sector fuses into an ice-colored arc.
At 12:59 → 01:00 both offset-pivot pointers retrace smoothly; during each hour
the minute hand reaches the 60 stop and returns to zero. The pointed registration
marks, chapter glyphs, date badge, spacing and all three palettes are retained.

The default face is the original Glacier design; the watch editor offers only
**Color palette** (Glacier, Ivory, Mono) and the meaningful **Weather / custom
data** provider slot. The default-empty slot preserves the original built-in
weather display, including live system temperature and condition and, when
available, position against today's low/high. If a user chooses a data provider,
its actual short text, ranged value or monochromatic image replaces only that
weather area. No fictional values, fixed demo data, inert settings or schedules.

The weekday is mapped from WFF's Sunday-first enumeration to the original
Monday-first indicators. A missing weather report displays an unavailable
symbol and --, not the concept's sample 4°. A stale-but-available report includes
a small indicator. All sixteen documented condition codes and unknown codes have
explicit weather symbols. The system's preferred temperature unit is respected.

AOD keeps the two hands, full digital time, coarse hour graduations, minute
ticks, date and weather/selected provider. The original outlined highlighted hour
and subdued palette are preserved. It uses no second-driven motion.
The clock remains 12-hour as authored.

## Build and verify

The source is native WFF XML with no Reference DAG, no dynamic color Transform,
no custom font fallback and no flattened full-face time combinations. Dynamic
geometry is analytic from system clock, date, weather and selected provider.
Only compact reusable masks for original glyph outlines and weather icons are
generated. The renderer-specific antialiasing of blended vectors/ink may differ
slightly. Untuned native ambient transitions depend on the device renderer.

```sh
python3 source/gen.py --xml        # Reauthor deterministic WFF and strings
python3 generate-assets.py         # Rebuild into a temporary stage and verify SHA-256
python3 generate-assets.py --verify-only
python3 source/layout_test.py      # Actual XML host math / source geometry proof
```

Generation requires the parent collection's pinned Node, Inkscape and Pillow.
The pure original concept SVG is invoked without Sharp or its video dependencies;
original design and outlines are preserved under `source/concept`.

## Verified scope

- Google's official validator accepted the same native XML under WFF 2, 3,
  4 and 5. The source manifest follows the collection's WFF4/API36 layout;
  FastWWF selects/adapts the verified target.
- Native resource-only WFF4 APK built with AAPT2 and passed signature,
  ZIP alignment, 116 drawable-reference audit and Google's memory evaluator.
- The host proof exercised 4,472 native XML scene states (all wall-clock minutes,
  active and AOD, motion near each hour boundary, multiple weather and optional
  provider cases). Eleven source fixture comparisons at 960×960 yielded mean
  absolute RGB difference at most 0.461/255. AOD fixture illumination is ~6.85%.
  The picker preview is the original source fixture; its weather/date are samples.
- This is a host build and SVG/model proof, not a physical GW7 device test.

## Licenses

Original Carry design and native port: GPL-3.0-or-later. Google Sans Flex/
Google Sans Code-derived original glyph outlines retain the respective SIL Open Font
License 1.1 and attribution. The collection restores full notices during generation.
No Google or Samsung affiliation is claimed.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Carry/source/CREDITS-ORIGINAL.md).
