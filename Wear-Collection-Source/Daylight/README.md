> Sources only. Build the face and generate its previews using the collection instructions.

# Daylight

A sun travels over a chart between sunrise and sunset. At night a crescent tracks the interval from sunset to the next estimated sunrise. The chart shows the fraction of that interval that has elapsed. It does not measure UV levels, solar altitude or lunar phase. The two small labels give the estimated local sunrise and sunset. The clock follows the watch's 12 or 24 hour setting.

| Editor option | Choices in default order |
| --- | --- |
| Palette | Apricot, Ice, Blossom, Meadow |
| Solar city | Time zone representative or one of 42 preset cities |
| Sky chart | Daylight bars, Dotted horizon |
| Date | Show, Hide |

**Set your city.** Time zone representative matches the watch's exact zone ID to one sample city. For example, Asia/Almaty selects Almaty. Choose Astana or Shymkent manually when appropriate. An unmatched zone shows SELECT CITY. The watch always supplies the civil date and UTC offset, including daylight saving. Choose a city in your current time zone for local results. No GPS, network, or background service is used.

**Estimates.** The model evaluates the [NOAA solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) for the current day at noon, with east-positive longitudes and the standard 90.833° zenith. The hour angle is clamped before taking its inverse cosine. Outside normal sunrise conditions, the chart follows the 24-hour clock and the label becomes POLAR DAY or POLAR NIGHT. Rounded city coordinates, an ideal horizon, the current UTC offset and reuse of today's times overnight can introduce differences from local tables, especially around DST changes or high latitudes. Edit the sites array in face.js to add a location, then regenerate.

**AOD** keeps a lighter-weight time and the optional date. The chart and solar labels disappear to reduce lit area.

The four examples show a night, dotted chart, polar day and unknown zone. See [setup and checks](../README.md) and [credits](../../Licenses/Wear-Collection-Source/Daylight/assets/NOTICE.txt).

## Presets

| City | Automatic zone match | Latitude | Longitude |
| --- | --- | --- | --- |
| Almaty | Asia/Almaty | 43.24 | 76.89 |
| Astana | Manual | 51.17 | 71.43 |
| Shymkent | Manual | 42.32 | 69.59 |
| Aktobe | Asia/Aqtobe | 50.28 | 57.17 |
| Atyrau | Asia/Atyrau | 47.11 | 51.91 |
| Bishkek | Asia/Bishkek | 42.87 | 74.57 |
| Tashkent | Asia/Tashkent | 41.3 | 69.24 |
| Moscow | Europe/Moscow | 55.75 | 37.62 |
| Saint Petersburg | Manual | 59.94 | 30.32 |
| Yekaterinburg | Asia/Yekaterinburg | 56.84 | 60.6 |
| Novosibirsk | Asia/Novosibirsk | 55.03 | 82.92 |
| Berlin | Europe/Berlin | 52.52 | 13.4 |
| London | Europe/London | 51.51 | -0.13 |
| Paris | Europe/Paris | 48.86 | 2.35 |
| Madrid | Europe/Madrid | 40.42 | -3.7 |
| Rome | Europe/Rome | 41.9 | 12.5 |
| Kyiv | Europe/Kyiv | 50.45 | 30.52 |
| Warsaw | Europe/Warsaw | 52.23 | 21.01 |
| Helsinki | Europe/Helsinki | 60.17 | 24.94 |
| Tromso | Manual | 69.65 | 18.96 |
| Istanbul | Europe/Istanbul | 41.01 | 28.98 |
| Dubai | Asia/Dubai | 25.2 | 55.27 |
| Delhi | Asia/Kolkata | 28.61 | 77.21 |
| Bangkok | Asia/Bangkok | 13.76 | 100.5 |
| Singapore | Asia/Singapore | 1.35 | 103.82 |
| Beijing | Manual | 39.9 | 116.41 |
| Shanghai | Asia/Shanghai | 31.23 | 121.47 |
| Tokyo | Asia/Tokyo | 35.68 | 139.69 |
| Seoul | Asia/Seoul | 37.57 | 126.98 |
| Sydney | Australia/Sydney | -33.87 | 151.21 |
| Auckland | Pacific/Auckland | -36.85 | 174.76 |
| New York | America/New_York | 40.71 | -74.01 |
| Chicago | America/Chicago | 41.88 | -87.63 |
| Denver | America/Denver | 39.74 | -104.99 |
| Los Angeles | America/Los_Angeles | 34.05 | -118.24 |
| San Francisco | Manual | 37.77 | -122.42 |
| Toronto | America/Toronto | 43.65 | -79.38 |
| Mexico City | America/Mexico_City | 19.43 | -99.13 |
| Sao Paulo | America/Sao_Paulo | -23.55 | -46.63 |
| Cairo | Africa/Cairo | 30.04 | 31.24 |
| Cape Town | Manual | -33.92 | 18.42 |
| Johannesburg | Africa/Johannesburg | -26.2 | 28.05 |


## Live data panel (1.3)
Open the native Wear OS face editor and select **Live data panel**: Original layout (default), Weather temperature, Heart rate, Daily steps, Battery, or Choose a complication. The four system-backed readings use actual WFF data and official Material Symbols. Missing readings show --; temperature follows the supplied C/F unit, including valid 0° and negatives, and available-but-errored weather data is marked !. No location permission or weather API is implemented by this resource-only app; the platform supplies availability. To select an actual data provider (weather, health, steps or another installed provider), select Choose a complication, then set **Live data source** in the editor. Supported native types are SHORT_TEXT, RANGED_VALUE and MONOCHROMATIC_IMAGE; the default source is EMPTY and leaves the original artwork unchanged. Provider icon/text/title and range are read from the provider; no guessed units. Empty provider mode shows only a neutral selection prompt. The alternate panel is active-only and AOD keeps the original dial. The panel replaces the active date chip when enabled; the original date stays when Original layout is selected.

Source authoring: collection root tools/data-panel.js, tools/xml.js, tools/proof.js, per-face face.js. Run npm ci && npm run generate from collection root. System/provider text uses the platform font to support the user's locale. Material Symbols original SVGs and Apache-2.0 license are in tools/material-symbols, with the notice embedded in each APK. Sample proof images use explicit illustrative values, not watch screenshots.

This updated APK is signed with a new common test certificate; the old quartet's signing key is unavailable. Android will not update a previously installed original quartet APK signed with its old certificate: uninstall that original first (local face settings may be lost) or sign your local rebuild with the original certificate. Do not uninstall as an automatic action. No physical-watch test.

## Reproduce generated assets (CI)

The editable source omits the generated PNGs and the five per-face static OFL font subsets. The upstream GoogleSansFlex.ttf, original vector geometry, shared outline cache and Material Symbols SVGs remain source inputs. From the collection root install Node.js 24, run npm ci (pinned @resvg/resvg-js 2.6.2), then install Python 3.10+ dependencies Pillow==13.0.0 and fonttools==4.61.1. Run python3 Daylight/generate-assets.py from any working directory using its full or relative path. Each local entrypoint renders only its own face in a temporary directory. It verifies every PNG dimension/decoded RGBA SHA-256 and every font binary SHA-256 before restoring omitted assets. It never rewrites final WFF XML, strings, settings or licenses. Use --verify-only to check a materialized tree. The original source timestamps are fixed during font derivation for deterministic TTF bytes. Intentional design changes require reviewing and updating generated-assets.json; a mismatch fails closed.

## License
Original authored watch face, source generator and artwork: GPL-3.0-or-later. Third-party components retain their original licenses. See ../../Licenses/README.md.

[Original concept credits and reference sources](../../Licenses/Wear-Collection-Source/Daylight/source/CREDITS-ORIGINAL.md).
