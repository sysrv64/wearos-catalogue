# Perch — native Wear OS face
A minute on a branch: the two-tone leaf reads hours, the ivory stem minutes,
and the small bird hops every ten seconds. Each new minute selects the original
clearance-tested plan. At the boundary it flies from the previous end to the
new first position. On steep or crowded hand angles the warm twig grows and
retracts with the flight. The model's blinking, wing motion, nodding, mirroring,
and six resting stops are retained, not a fixed frame. Always-on mode keeps
only minute-quantized hands, four numerals, eight small dots and a leaf outline.

The display is a native real local clock (12-hour dial) and does not use
simulated provider values. There is only one style setting: Sage, Mist or Maple.
One optional Wear OS provider slot is empty by default, outside the original
moving artwork. It accepts compatible short text or monochrome-image providers
and is hidden in ambient mode; it is not an extra menu setting. The default
matches the approved concept. Choose any provider explicitly in the native
editor if desired.

## Build from source
Use the catalogue's pinned Node 24, Python/Pillow, Inkscape generation tools:

```sh
python Perch/generate-assets.py
python Perch/generate-assets.py --verify-only
python Perch/source/generate.py --xml Perch/res/raw/watchface.xml
python Perch/source/verify-native.py --assets Perch/res/drawable-nodpi --out /path/to/new-proof
```

The collection build and publication scripts restore license files and regenerate
assets independently. This source contains no generated PNGs, installed font
binaries, signing credentials or APKs.

Native implementation uses actual WFF clock expressions and static original
vector masks, with a finite, mutually exclusive minute-plan decision tree.
All 720 plan selections and each transition pair derive from the retained
original JavaScript model. There is no Reference DAG and no pre-rendered movie.
The original seven color channels (including derived bark/vein) are selected
with one named palette list; the WFF ColorConfiguration swatch allows at most
five values, so we use finite WFF4 color transforms to preserve exact colors.

## Verification
Run the face-local source checks to reproduce numerical and raster comparisons.
The software evaluator reconstructs native WFF transforms and uses the exact
generated PNG masks; it is not an Android renderer. Original geometry and
motion were checked at every whole second of 12 hours, plus fractional
flight/hop/nod/blink boundaries. Native WFF4/5 XML validation, actual resource
compile, signature/ZIP alignment and official memory evaluator passed.
No physical watch, watch editor or GPU/power test has been performed.

## Licenses
Original authored face geometry and code: GPL-3.0-or-later.
Google Sans Regular outlines: SIL Open Font License 1.1; see the catalogue's
centralized Licenses/Wear-Collection-Source/Perch and the original
source/concept/font-sources.txt. The generation process includes its notices.
No affiliation with Google.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Perch/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).

## Fixed-facing flight optimization

The fifty-one transition pairs between fixed same-facing bird poses use a
constant signed mirror scale. The previous fractional-second condition and
width calculation always returned that constant; no moving angle, flight
trajectory, wing, nod, blink, resting pose or AOD behavior was removed.
`python source/test_flight_facing.py` verifies these pairs at every millisecond
in the flight interval. Ten actual host control renders are pixel-identical
before and after; WFF4/5 validation passes.
