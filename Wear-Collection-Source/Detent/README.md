# Detent — Cal.60

A sixty-tooth enamelled seconds ring, released by a small lever at six.
The exposed balance oscillates under a fixed silver bridge, with gold cogs,
a moving inner spiral and exact local-time faceted hands. Carbon, Atlantic
and Moss are the three authored finishes.

Native Wear OS Watch Face Format 4 (resource-only). All four WFF2–5 schema
profiles were checked. The optional native complication starts empty.
AOD retains the four luminous numerals, scale and two hands with
minute-only timing; the mechanism is hidden.

The native scene, geometry and generated layers are reproducible:

```sh
npm ci --prefix source/concept --omit=dev
python3 generate-assets.py
python3 source/generate.py
python3 source/runtime_test.py
```

The original renderer, outline data, source tools, original README and
credits are retained verbatim in `source/concept/`. The port composes
small source-derived raster sprites using native WFF time expressions,
transforms, conditional palette selection and an aperture mask. The
return spring and anchored spiral use bounded 17/25-position sampling;
the lever, seconds ring, cogs, balance spokes and hands use continuous
native rotation. No executable watch-face code, video or full-frame
animation is included. Original concept images and HTML are not build
inputs.

Original work and port: GPL-3.0-or-later. Barlow Condensed outlines retain
the included SIL OFL 1.1; see `licenses/Barlow-OFL.txt` and the unchanged
original credits in `source/concept/README.md`.

Host preview is a source-composed fixture, not a physical-watch
screenshot. Actual animation cadence, display rendering and battery
consumption require device testing.


## Original credits
See [the preserved original concept credits](../../Licenses/Wear-Collection-Source/Detent/source/CREDITS-ORIGINAL.md). Third-party license texts are indexed centrally.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
