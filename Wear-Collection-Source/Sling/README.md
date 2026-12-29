> Sources only. Build the face and generate its previews using the collection instructions.

# Sling

The larger badge gives the hour on a 12-hour dial. The smaller one gives the two-digit minute. A tapered curve connects their centers. A moving bead follows that same curve once per minute. The hour badge pulls inward as the two hands approach. Date and metric move to clear positions around the face.

| Editor option | Choices in default order |
| --- | --- |
| Palette | Mint, Orchid, Marigold, Pool |
| Connection | Ribbon, Fine line, None |
| Seconds | Along the ribbon, At the edge, Off |
| Minute marks | All, Hours only |
| Extra dial | Heart rate, Steps, Battery, Off |
| Floating date | Show, Hide |

The seconds bead moves to the rim when the connection is disabled or the usable span is too short. The hour pointer shortens near the minute badge and disappears at near-coincidence. The hour number stays visible. Battery is a percentage, steps are today's total and pulse is in beats per minute. A missing or zero heart rate displays two dashes when the platform supplies a nonpositive value.

**AOD** keeps the two numbers, thin outlines and hour marks. The ribbon, second, date and metric are removed.

The examples show midnight, a fine line with battery, disconnected badges with steps and a minimal ribbon. See [setup and checks](../README.md) and [credits](../../Licenses/Wear-Collection-Source/Sling/assets/NOTICE.txt).


## Live data panel (1.3)
Open the native Wear OS face editor and select **Live data panel**: Original layout (default), Weather temperature, Heart rate, Daily steps, Battery, or Choose a complication. The four system-backed readings use actual WFF data and official Material Symbols. Missing readings show --; temperature follows the supplied C/F unit, including valid 0° and negatives, and available-but-errored weather data is marked !. No location permission or weather API is implemented by this resource-only app; the platform supplies availability. To select an actual data provider (weather, health, steps or another installed provider), select Choose a complication, then set **Live data source** in the editor. Supported native types are SHORT_TEXT, RANGED_VALUE and MONOCHROMATIC_IMAGE; the default source is EMPTY and leaves the original artwork unchanged. Provider icon/text/title and range are read from the provider; no guessed units. Empty provider mode shows only a neutral selection prompt. The alternate panel is active-only and AOD keeps the original dial. In data-panel mode the dial is scaled and shifted as a whole to create a collision-free lower strip; the original moving pointers, clock and other selected readouts remain. The other readout selector can be used independently.

Source authoring: collection root tools/data-panel.js, tools/xml.js, tools/proof.js, per-face face.js. Run npm ci && npm run generate from collection root. System/provider text uses the platform font to support the user's locale. Material Symbols original SVGs and Apache-2.0 license are in tools/material-symbols, with the notice embedded in each APK. Sample proof images use explicit illustrative values, not watch screenshots.

This updated APK is signed with a new common test certificate; the old quartet's signing key is unavailable. Android will not update a previously installed original quartet APK signed with its old certificate: uninstall that original first (local face settings may be lost) or sign your local rebuild with the original certificate. Do not uninstall as an automatic action. No physical-watch test.

## Reproduce generated assets (CI)

The editable source omits the generated PNGs and the five per-face static OFL font subsets. The upstream GoogleSansFlex.ttf, original vector geometry, shared outline cache and Material Symbols SVGs remain source inputs. From the collection root install Node.js 24, run npm ci (pinned @resvg/resvg-js 2.6.2), then install Python 3.10+ dependencies Pillow==13.0.0 and fonttools==4.61.1. Run python3 Sling/generate-assets.py from any working directory using its full or relative path. Each local entrypoint renders only its own face in a temporary directory. It verifies every PNG dimension/decoded RGBA SHA-256 and every font binary SHA-256 before restoring omitted assets. It never rewrites final WFF XML, strings, settings or licenses. Use --verify-only to check a materialized tree. The original source timestamps are fixed during font derivation for deterministic TTF bytes. Intentional design changes require reviewing and updating generated-assets.json; a mismatch fails closed.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Sling/source/CREDITS-ORIGINAL.md).
