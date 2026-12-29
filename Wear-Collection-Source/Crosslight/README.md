# Crosslight

Crosslight is a native, resource-only Wear OS Watch Face Format port of the approved concept. A prismatic field sweeps from left to right during even minutes and back during odd minutes. The custom monoline 24-hour time and local date are updated by the watch, not baked into the glass.

- Prism, Ember and Glacier native editor palettes preserve the original design.
- The optional data slot defaults to EMPTY. Select a native data provider to display real short text, ranged values or a monochrome icon; the default remains exactly the approved face.
- Ambient uses slimmer time numerals, the real date and an immobile faded crossing on black. Active animation is never evaluated for ambient display.

## Asset generation

```sh
npm ci --prefix source/concept --no-audit --no-fund
python3 generate-assets.py
python3 source/layout_test.py
```

Node 24, pinned Sharp/libvips, Pillow and its lossless WebP encoder reproduce the source assets. Host SVG proof also uses the same pinned Sharp renderer. No generated art, fonts or APKs are committed in the clean source package.

The original concept's complex folded polygons change shape continuously. Their lower 272-pixel strip is sampled every two seconds across one half-period; adjacent strips blend by the real fractional second and are reused in reverse on odd minutes. There is no baked time/date/complication. All polygon vertices remain below y=208; the upper strip is shared and its weak moving fold gradient is rendered directly in WFF, together with the precise continuously moving crossing edges and their radial highlight. This full-resolution decomposition respects the official active-memory limit. All artwork stays at the authored 480-unit geometry.

See source/concept/README.md for the complete original concept description and credits. Original concept source and outline cache are preserved without edits. Exact Lato license and notice files are restored from the collection's separate Licenses directory and embedded into built watch faces.

No physical device test is claimed. User data is supplied by Wear OS and is not collected by this face.


## Original credits
See [the preserved original concept credits](../../Licenses/Wear-Collection-Source/Crosslight/source/CREDITS-ORIGINAL.md). Third-party license texts are indexed centrally.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
