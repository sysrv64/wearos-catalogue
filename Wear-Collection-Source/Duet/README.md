> Sources only. Build the face and generate its previews using the collection instructions.

# Duet

Resource-only WFF 4 implementation of the supplied Wear Quartet concept. API 36 / Wear OS 6 and 7. See face.json for details. The preview PNGs are geometry proofs, not device screenshots.

## Generate runtime assets (required before building)

The source-only tree omits the generated PNGs listed in `generated-assets.json`. On Debian 13 (trixie/x86-64):

```sh
apt-get update
apt-get install -y --no-install-recommends python3 python3-pil librsvg2-2 libcairo2 libglib2.0-0t64 tzdata
python3 generate-assets.py
python3 generate-assets.py --check
```

The entrypoint resolves its own directory, so it also works when called by an absolute path from another working directory. It uses only this face's existing source geometry, stages output and checks each exact decoded RGBA checksum/dimension before installing a file; it never rewrites the WFF XML, editor configuration, Android manifest, QA proofs or source art. The proven environment is Debian 13 x86-64, Python 3.12.16, librsvg 2.60.0, Cairo 1.18.4, GLib 2.84.4 and Pillow 13.0.0. Other dependency versions are accepted only when the manifest's pixel checks pass. The outline JSON and original Material Symbols SVGs are the retained input sources, not pre-rendered bitmaps. Full concept/proof regeneration is separate from this CI asset-only command.

## Regenerate

From this directory, run `python3 source/generate.py` (Python 3.10+, librsvg-2, libcairo, and Pillow + DejaVu Sans for host fixture text; all time numeral outlines and fallback SVGs are local).

## Build

Use the Android SDK Build Tools, API 36 android.jar, a local Android debug key, and official Google WFF validator and memory JARs.

```sh
python3 generate-assets.py
python3 build.py build . --tools "$BUILD_TOOLS" --android "$ANDROID_JAR" --key "$DEBUG_KEY" --validator "$VALIDATOR_JAR" --memory "$MEMORY_JAR" --out build/Duet.apk
```

See the included source and license notices. Debug APK is not a store-release signing artifact.

## Revision 1.1

Restored exact original constant separator colors and geometry (removed non-original pulse). Native groups use the device-local zone plus a selectable remote IANA zone; shared minutes split when offsets differ, and AM/PM remains explicit in 12-hour mode. AOD preserves both toned city fields and solid original glyphs; no second animation.

Run `python3 source/check_aod.py` (Pillow required) for the reproducible full-day AOD proof. 

## Editor customization (v1.2)

Palettes: Ice & sun, Orchid & jade, Graphite & coral. Default matches v1.1 pixel-for-pixel. Hour format: follow device, force 24-hour, or force 12-hour. Both cities retain their actual IANA time zones and the correct AM/PM indicator.

Real WFF4 ListConfiguration choices drive colorRgb transforms on shared assets. No extra full-face bitmaps are used for palettes. Run `python3 source/check_aod.py` (Pillow required) to verify all palette and mode proofs.

## Data providers (v1.3)

The two independent slots occupy the otherwise empty upper-right and lower-right areas, avoiding both city times and shared minutes. Edit the face on Wear OS and choose a provider in Upper and lower data (2). The default Empty option leaves the v1.2 active and ambient artwork unchanged. Supported types: SHORT_TEXT, RANGED_VALUE, GOAL_PROGRESS, MONOCHROMATIC_IMAGE. Compatible weather, battery, heart and step providers are supplied by installed apps; no network or sensors are polled by this resource-only face. Provider-supplied text, titles, mono icons and range limits are used without assuming units. A generic Material Symbols monitoring glyph is a fallback only when no icon or title is supplied. Provider values in the host fixture images are synthetic and explicitly not device readings.

Run `python3 source/check_complications.py` for XML, provider-branch and geometry/range checks, and AOD brightness over the twelve synthetic fixture states. The device uses its synchronized font (not the host rendering font). Weather/health/provider availability, permissions, tap actions and runtime editor behavior need verification on real Wear OS hardware.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Duet/source/CREDITS-ORIGINAL.md).

## Regional selection
Apply source/region_upgrade.py to the native XML after the palette-expansion pass. The source-only archive already contains the resulting native XML and metadata. Historical concept renders remain labelled fixtures; the watch clock uses the device-local zone.

## Colorways

The authored WFF palette expansion and genuine editable accent roles are recorded in `source/palette-expansion.json`. The original asset generator still rebuilds the exact source art; see [palette authoring](../tools/PALETTE-EXPANSION.md).
