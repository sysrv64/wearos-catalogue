# Native and artwork colorways

The authored scene remains canonical under each face's `res/raw/watchface.xml`.
Its existing face-local `generate-assets.py` rebuilds the exact original
procedural bitmaps and fonts. Palette additions introduce no extra source
assets or decoded bitmap copies. Color shifts use WFF's own
`HsbFilter` on full-color artwork, preserving texture, alpha, lighting,
geometry and movement. Literal chromatic colors are rotated with the same
hue angle; neutral colors and opacity are unchanged.

The face-local `source/palette-expansion.json` records its authored
colorways, actual editable native roles, and deliberate role palettes.
To rebuild the XML from a pristine pre-expansion authoring result, use:

```sh
python tools/palette-expansion.py FACE_DIRECTORY
```

Run that after the existing XML authoring generator, **only on a fresh
pre-expansion copy** of the XML, face metadata and strings. The recipe rejects
reapplication. CI's ordinary asset regeneration verifies the original
hash-bound bitmaps and builds the canonical upgraded WFF scene unchanged.

Several texture-heavy designs intentionally retain authored list colorways.
They cannot truthfully expose arbitrary RGB recoloring of a multicolor
image without discarding its internal shading. Native `accent_palette`
controls only directly bound typography, monochrome masks or vector
attributes. Where a face also has a `custom_accents` list option, choose that
mode to activate editable native roles without changing the existing
artwork; selecting older authored styles preserves their authored colors.
Independent accents, for example Crosslight's time and metadata, do not
require this mode. The original default artwork and native default color
roles are preserved.

For Escapement, the native accent mode shares the original Sage branch rather
than cloning a complete reference-heavy scene. This preserves older
FastWWF compatibility and exposes four additional native RGB presets.
