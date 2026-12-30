# Skyfold

A physical split-flap clock suspended above live weather and a layered mountain panorama.

The approved artwork is preserved in `source/concept`. The original 640 ms cosine
leaf projection and 85 ms delayed hour use native WFF transforms; the original
numerals/plate gradients, C++ volumetric clouds, hills, sun and moon are extracted
straight from its renderer. Reduced motion freezes the art and skips the flip.
The AOD uses the original outlined cards, pale numerals, single ridge and symbols.

## Native weather and customization

The **Weather view** native setting selects current conditions or the actual
three-hour forecast. Native WFF has no persistent arbitrary tap-controlled state
for synchronizing forecast art and text; the concept's standalone weather flap
gesture is consequently replaced by this explicit editor selection. Ambient
always shows the actual current observation. WFF also does not expose the city
as a weather data source, so the label is CURRENT rather than a made-up location.
Weather availability/error is respected, including zero/negative temperature,
device preferred units, and an explicit STALE indicator for cached data. All
documented weather enums have a visual category and the provider's condition
name. Unknown or missing data shows neutral art and -- where appropriate.
No fixed sample weather is present in runtime XML.

Original, Warm and Ice are native five-role color palettes. Reduced motion
and an optional real complication are selectable; the provider is EMPTY by
default and hidden in AOD.

## Build

```sh
npm ci --prefix source/concept --no-audit --no-fund
python3 generate-assets.py
python3 source/runtime_test.py
```

Node 24 and pinned Canvas 0.1.100, Python/Pillow/FontTools, GCC C++17 with
OpenMP. The face regenerates its C++ cloud texture and all derived PNGs and
font; the cloud asset is not checked in. Asset hashes are checked before
publishing. The original demo can be recreated from its retained source;
the concept's example city and weather are illustrative demo inputs only.

The original credits and notice are preserved verbatim in
[source/concept/README-original.md](source/concept/README-original.md). Roboto
outline subset carries the original SIL Open Font License at
[licenses/Roboto-OFL.txt](../../Licenses/Wear-Collection-Source/Skyfold/licenses/Roboto-OFL.txt). The original study states that no reference artwork is bundled.
Owned source/artwork is GPL-3.0-or-later; third-party licences remain in force.


## Original credits
See [the preserved original concept credits](../../Licenses/Wear-Collection-Source/Skyfold/source/CREDITS-ORIGINAL.md). Third-party license texts are indexed centrally.

## Shared weather motion

Current weather and the three-hour forecast select the same authored sky-front
geometry. The shared foreground keeps all 172 original rain streaks, cloud
drift, and both flap animations, but does not duplicate their expressions or
scene nodes. The active weather mode and observation select the same art as
before; the data labels remain source-specific and AOD is unchanged.
`python source/runtime_test.py` checks 69,120 flip/pivot states and 12,292
glyph/weather cases. Seventeen before/after host control renders have identical
decoded RGBA pixels; device-selected weather text font remains unverified on
host. Native source WFF3–5 schemas pass, with existing WFF2 adaptation required.
