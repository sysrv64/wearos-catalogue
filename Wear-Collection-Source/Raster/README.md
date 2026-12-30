# Raster

A native, resource-only Wear OS watch face based on the approved Raster concept. The original two drawings of each numeral, exact 9 × 11 matrices, spacing, positions, palette, calendar outlines and 60-second scanner are retained. No app logic, clock snapshots, frame sequences or proprietary reference assets are included.

The two independently masked native groups reveal the original solid glyphs above the scanner and the original dot patterns below it, using live `SECOND_MILLISECOND`. The orange chord and its endpoints use the source equation. At :30 the scanner crosses y=240. On the next minute all glyph selectors update using the actual local time. AOD uses the same numeral geometry as thin outlines, with only the calendar; the optional complication and all seconds-dependent groups are hidden. Platform refresh cadence and actual OLED/device behavior have not been tested.

Three native color palettes are available; the original is default. A complication slot is optional and empty by default, preserving the original composition.

## Build and edit

Python 3 and Pillow 13.0.0 are sufficient to regenerate the exact source-derived PNG resources. No fonts need downloading: the retained code-only outline table contains the exact approved OFL characters.

```sh
python3 source/generate.py
python3 generate-assets.py
python3 source/runtime_test.py
```

Generated assets are checked against decoded RGBA hashes; the repository excludes generated PNGs and supplies them at build time. The generated `res/raw/watchface.xml` is also stored for native WFF packaging.

## Credits and licences

Raster is an independent original design that grew from an external visual study. The original author states that no vendor watch artwork, logos or proprietary reference font files are used. Original display glyph drawings, dot matrices and study are by the Capstan and Raster contributors (2026); their MIT notice and original design references are preserved in `licenses/`. This native port and original generator code are GPL-3.0-or-later.

- Doto, Copyright 2024 The Doto Project Authors (https://github.com/oliverlalan/Doto), SIL OFL 1.1. Calendar outline table retains ROND 100, weight 850.
- Space Mono, Copyright 2016 The Space Mono Project Authors (https://github.com/googlefonts/spacemono), SIL OFL 1.1. Original regular outlines are used for seconds.
- See `licenses/Doto-OFL.txt` and `licenses/SpaceMono-OFL.txt`, and `licenses/REFERENCES.md` for the original design study credit links.
