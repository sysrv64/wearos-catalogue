> Sources only. Build the face and generate its previews using the collection instructions.

# Mitosis

A diagonal membrane pinches between two colored lobes, displaying live hours and minutes. The outside shows the native date and heart-rate reading when available.

## Visual restoration (1.1)

Original contour, gradient and organic texture, exact source type() kerning and format() scaling, date and pulse scales restored, live native heart-rate numeric range 1–300 and missing fallback.

**AOD:** Original separated cell membrane contours, organic details and original narrow type() glyph geometry.

Original outline paths are rendered at 3× supersampling, with larger active textures kept at bounded logical size and small active textures retained at 2× resource density. 960×960 proofs use the same resource geometry as WFF at its logical 480×480 coordinate space.

Resource-only Watch Face Format 4, Wear OS 6+ (API 36), one test-signed APK. No executable app code or networking. PNGs are source-derived software proofs, not device screenshots. Original art in source/reference permits direct comparison.

## Native Wear OS editor (1.2)

Long-press the watch face, then choose Edit/Customize on the watch. These settings are declared in WFF, not a companion APK. Original active and ambient states stay the defaults.

- **Membrane motion:** Living membrane, Steady membrane (default: Living membrane).
- **Readings:** Date and heart rate, Date only, Heart rate only, No readings (default: Date and heart rate).
- **Always-on display:** Cell outlines, No cell outlines (default: Cell outlines). Only changes actual dimmed always-on mode; the active preview intentionally stays unchanged. Each option shows an authored AOD thumbnail; selected native complications remain independent.

Three palette choices reuse the original multicolor artwork with native per-bitmap HSB color shifts. Original is unfiltered and unchanged. The editor options are independent. Steady membrane disables second-driven progress rather than showing frozen false seconds. Live heart-rate unavailability is shown as --.

Generated editor previews and the included tests exercise alternate options and modes. Native device editor presentation remains to be verified on actual hardware.

## Real data and color choices (1.3)

Two native complication slots are available: Upper right, Lower left. Both default to EMPTY, so the original face is unchanged. Long-press the watch face, choose Edit/Customize, and choose any installed compatible data provider (e.g. weather, heart rate, steps, battery, or application shortcut). The watch OS provides the actual value and provider icon; available choices depend on installed apps and permissions. Supported types: SHORT_TEXT, RANGED_VALUE, GOAL_PROGRESS, MONOCHROMATIC_IMAGE, EMPTY. Provider icons take precedence over titles; titles or a neutral Material Symbols monitoring icon are used when an icon is absent. Ranged/goal values prefer provider text, otherwise use the actual numeric value without invented units. Ambient uses the provider ambient icon when available, and otherwise the regular icon in a dimmed palette. No samples are baked into the actual slot data.

Color palettes: Chlorophyll, Aurora, Coral. Native palette list swatches use the original multicolor art; the original has no filter.

The two fixture_complications PNGs use illustrative weather/steps to demonstrate slot positions, not current readings or actual device captures; alternate palette PNGs approximate HSB rendering. Material Symbols license and SVG sources are in source/reference/symbols; runtime contains only its neutral fallback icon.

## Generated assets (source checkout)

581 raster Android resources and symbol masks (7,585,817 authored bytes, including two small AOD editor icons) are intentionally not tracked. From any working directory run:

```sh
python /path/to/Mitosis/generate-assets.py
python /path/to/Mitosis/generate-assets.py --verify-only
```

The entrypoint generates only Mitosis through its original outline and geometry code in a private temporary directory. It validates each asset's exact RGBA SHA-256 and dimensions against generated-assets.json before copying the listed resource files. It never overwrites the final WFF, manifest, strings, or application metadata. If a hash differs, the entire set is rejected before installation.

Verified generation environment: Debian 13 (trixie), CPython 3.12.16, Pillow 13.0.0, Cairo 1.18.4, librsvg 2.60.0, GLib/GObject 2.84.4, and DejaVu Sans for fixture rendering. Install the native Cairo, librsvg, GLib/GObject, fonts-dejavu-core and Inkscape 1.4 packages and the pinned Pillow version from the collection CI environment. The reference outline JSON, original concept JS, licensed original symbol SVGs and any original reference fonts are maintained as inputs. The original code may emit additional previews, but they remain in the temporary directory and are not added to the source checkout.

## Rebuild geometry

Python 3.10+, Pillow, system libcairo and librsvg:

```sh
python source/generate.py --face Mitosis --output ../regenerated
```

Generator writes a new project and never overwrites an existing project. See the collection build.py for build tooling and checks. Live wearable behavior and system overlays still require hardware verification.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Mitosis/source/CREDITS-ORIGINAL.md).

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).

### Compact provider geometry

After the palette-expansion recipe, run
`python source/compact_slots.py res/raw/watchface.xml`. This postpass shares
the eight independent populated provider geometry trees across all five
palette options. It retains the exact original provider colors as finite
native WFF transformations; FastWWF lowers those decisions to static colors
for older formats. Full-color animated dial and pulse textures deliberately
retain their native HSB filters, preserving the authored RGB and alpha values.
Ordinary asset regeneration leaves the compact canonical XML untouched.
