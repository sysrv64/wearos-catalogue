# Overtone — native Wear OS face

A luminous silk ribbon derived from the original mobile-display study. Two rows of
original outlined digits show the real 24-hour clock; the uppercase English date
uses the exact original Lato outline cache. The bright warm loop rises with the
watch's actual battery percentage, not a demo value. Violet, Azure and Crimson
are the three original palettes. An optional standard short-text or monochrome
provider (empty by default) is hidden in ambient mode. No extra time/start/end
configuration, fake ambient controls, Kotlin code or permission-dependent data
is required in the WFF package.

## Native implementation

The bright knot is generated from the original cubic path, with live charge and
phase; its endpoints are native WFF dynamic line expressions, so the loop
continuously follows the exact analytic charge anchor. The three always-on
threads are native curves approximated by short line segments and use real
battery data without oscillation, glow or animated phase.

WFF cannot evaluate arbitrary Canvas cubic-path drawing and screen compositing.
The diffuse active ribbons therefore use the original source renderer at 11
charge levels and 12 evenly spaced phases. Four neighboring poses interpolate
with mathematically correct opacity weights, and each pose's anchor is aligned
to the real battery. This retains the original artwork, palettes and cyclic
motion with a bounded finite-image approximation. The diffuse ribbons are
softer than the high-resolution concept and not an exact arbitrary-path engine.
The actual 232-pixel raster is placed at intrinsic bitmap dimensions and scaled
by its native parent group to the authored display geometry; both official
Watch Face Push and standalone evaluator pass without dropping poses or detail.
The bright native knot retains its sharp live centerline. A missing or invalid
battery input suppresses the charge cue, never fabricating a reading.

## Reproduce source and assets

The source-only repository has no generated PNGs, font binaries, node_modules
or APKs. The per-face generate-assets.py installs pinned generator-only
@napi-rs/canvas 0.1.100 from the included lockfile into an isolated temporary
directory, regenerates 527 PNG resources, and verifies each RGBA SHA-256 and
dimensions before installing them. Node.js 24 (with npm), Python 3, Pillow,
network access to the npm registry, and the supported Linux x64 GNU environment
are the tested generation prerequisites.

    python Overtone/generate-assets.py
    python Overtone/generate-assets.py --verify-only

For developer XML and host proof regeneration, the source compiler uses the
original Overtone.cjs via source/assets.cjs. Install the exact same locked
dependencies in a temporary folder, set NODE_PATH to that folder's
node_modules, emit the model with node source/assets.cjs --metadata, and run
python source/generate.py --model /path/to/model.json. The generated
res/raw/watchface.xml is included in source. source/verify-native.py consumes
the actual emitted XML, compares its expression outputs to the unchanged
authorial drawing code, and renders host visual comparisons with the same
pinned canvas dependency. It also requires NumPy/Pillow.

## License and attribution

Original work and WFF port: GPL-3.0-or-later. This is an independent concept:
The original study considered external visual references and reports no reference assets. The original author explicitly
credits Crosslight for player/export scaffolding. The date outlines use Lato
Regular, copyright 2010–2014 tyPoland Łukasz Dziedzic, SIL OFL 1.1. Original author and licence notices are retained; optional reference prose is editorially neutralized in source/concept/README.md;
full OFL and notices are preserved in the collection's central Licenses
directory and restored to their original resource paths by CI. The independent
Node generator uses @napi-rs/canvas under MIT; its original license text is
included with the notices.

## Verification scope

The official WFF validators and memory evaluator verify the emitted resource
package. Native-expression host proof covers charge/phase, loop and ambient
segment endpoints, every clock minute and a leap year's dates. Host PNG fixtures
compare original art and emitted scene; these are not device screenshots.
Actual wearable rendering, frame cost, ambient luminance and power must still
be evaluated on hardware. See the source-bound catalogue
compatibility matrix.


## Original credits
See [the preserved original concept credits](../../Licenses/Wear-Collection-Source/Overtone/source/CREDITS-ORIGINAL.md). Third-party license texts are indexed centrally.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).

### Compact interpolated pose bank

After the palette-expansion recipe, run
`python source/compact_scene.py res/raw/watchface.xml`. The pass shares each
identical charge/phase raster across its neighbouring interpolation cells,
preserving original sample opacity, translation, HSB filter and source-over
order. Phase zero retains a separately ordered wraparound occurrence.
Use `python source/check-compact.py BEFORE_XML res/raw/watchface.xml` to compare
the actual selected commands across 122,610 battery/phase/palette states and
verify that the rest of the source scene is unchanged. No authored asset is
altered. These are host command proofs, not measured device frame timings.
