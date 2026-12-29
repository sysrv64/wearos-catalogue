> Sources only. Build the face and generate its previews using the collection instructions.

# Sunshift

Source-faithful revision: original procedural C++ material equations reproduced as separated rotating 960px day/night dial textures, warm halo/refraction rays/glass rim, soft independently projected SDF shadows, exact hour (127..193) and minute (28..197) capsule geometry, beveled surfaces, original solar and sunset pictograms, seconds counterweight and hollow AOD capsules. Four real selectable palettes: Midnight blue, Ice, Graphite and Sandstone. Default fixed north-bottom, optional north-top. This is not compass-driven. Solar altitude, azimuth and estimated sunset use a selectable, labelled reference city. Auto chooses a representative city from a known IANA timezone; for unknown zones it asks for a city and does not fabricate sunlight data. Hands/date stay device-local.

## Build and edit
Resource-only WFF4, API36, versionCode 4. Run `python3 source/generate.py .` to regenerate XML/assets/proofs (Python, Pillow, NumPy; Ghost Lap also Node.js and Inkscape). Use the shared WFF build helper and official SDK/validator/memory tools to build and sign. Debug key not included. The original concept source (including font notices) is preserved under source. The proofs are generated renders of actual drawable assets, not device screenshots. No physical watch or emulator run.

## Font notices
Google Sans Flex subset under SIL OFL 1.1; original concept DM Sans outline derivatives include OFL 1.1 in original concept source. Notices in licenses and res/raw/notice.txt.

## Watch editor customization

- **Palette** — Midnight blue, Ice, Graphite, Sandstone. Default: Midnight blue.
- **Dial orientation** — North at bottom, North at top. Default: North at bottom.
- **Seconds hand** — Show seconds, Hide seconds. Default: Show seconds.
- **Solar readouts** — Show altitude and sunset, Hide altitude and sunset (date and solar lighting remain). Default: Show altitude and sunset.

All controls are native WFF ListConfiguration options; they change the rendered watch face and preserve the revision-2 default appearance, both active and ambient. Render proofs are included in the separate photo collection.

## Optional provider data
Slot 1 is a native user-editable Wear OS complication (empty by default). Select any compatible installed SHORT_TEXT, RANGED_VALUE or MONOCHROMATIC_IMAGE provider in the system watch face editor (e.g. weather, battery, health or steps if offered). Actual data and units come from the provider; no data is fabricated. The provider icon is preferred, with a neutral Material Symbols monitoring icon for missing text-provider imagery. Ranged values without provider text use the raw number with no inferred units. Text uses SYNC_TO_DEVICE. Slot is active only; original AOD unchanged. The separate provider fixture PNG is a synthetic preview, not a live device reading.

## Clean asset generation

The committed source omits manifest-listed generated resources. Run `python3 generate-assets.py` from this folder (or invoke the script by absolute path from any cwd) before packaging. The entrypoint stages original source code in a temporary directory, renders assets, checks exact decoded RGBA hashes and dimensions or binary SHA-256 for fonts, and installs only verified assets. It never rewrites the final WFF XML, settings strings, or editor data. `python3 generate-assets.py --verify-only` verifies the installed assets. See the collection CI for the pinned environment.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Sunshift/source/CREDITS-ORIGINAL.md).

## Regional selection
Apply source/region_upgrade.py to the native XML after the palette-expansion pass. The source-only archive already contains the resulting native XML and metadata. Historical concept renders remain labelled fixtures; the watch clock uses the device-local zone.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
