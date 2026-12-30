# Lustre

Twelve curved light boundaries mark exact hour angles. The sector containing
the minute hand opens into five finer pleats, crossfading to the neighboring
sector around each five-minute boundary. Its active reflection follows the
seconds needle. The original palette ramps, radial bend, five-fold optical
formula and hand geometry derive from the supplied concept, not any reference
watch face resources. A relative rotating mask approximates the original live
specular lighting without pre-rendering 60 second frames.

Native WFF4 draws a real hour, minute and seconds hand from local clock data.
Three selectable palettes (Bloom, Lagoon, Ember) contain their respective
original 12 radial gradients. The optional seconds needle toggle really removes
the needle, not the field motion. A bottom native complication is empty by
default; providers may be selected independently. Ambient retains the same
geometry, minutes-only hour/minute hands and fixed minute-sampled reflection.
The original full-field glow exceeded the project's OLED lit-area budget, so
the interior glow is compressed below RGB 8 and highlights are concentrated
at the edge; the design is otherwise unchanged.

## Rebuild and test

Requires Python 3, NumPy and Pillow. Run `python3 generate-assets.py` to
regenerate and verify source-derived PNG resources. `source/compile_wff.py`
reproduces the canonical XML. `python3 source/runtime_test.py` checks cyclic
fan boundaries, rendered geometry, palette distinctness, ambient lit-area and
all resource names. The original interactive study and source are kept in
`source/concept`; its optional desktop font downloader is hash-pinned.
Lustre itself uses no downloaded template font or font asset.

Previews are software layer composites; they are not Wear OS or physical GW7
screenshots. The native renderer and OLED appearance must be verified on a
real device. Active fan opacity now uses 1 Hz declarative target samples
with native 15 fps linear interpolation. Consecutive targets bracket the
authored continuous opacity; the host-model interpolation deviation is less
than 0.065 in the 0–255 alpha range. The directly evaluated initial target can
lead the decorative fan by one second (at most 7.09 alpha units). Actual
frame cadence and animation startup are device-dependent. Active fan base
opacity is zero to prevent inactive fans flashing if a renderer interpolates
from base values on cold wake; a visible fan might fade in on that wake. Hand bearings,
palette artwork, and ambient opacity are unchanged. For research references,
see `source/concept/REFERENCES.md`.
Original catalogue work: GPL-3.0-or-later. Original concept's permissive MIT
notice and optional Inter font OFL are preserved.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
