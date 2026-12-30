# Axial

Read outwards from the central hour. The fixed reading window shows exact minutes and seconds while the two numbered scales rotate beneath it. The custom transfer dot travels toward the window on a minute boundary and reaches the central hour at the hour boundary.

Six native **Flavors** (Iris, Snow, Mint, Solar, Lilac, Rose) bind the three independent color roles and layout options in one operation in the Wear OS companion. Every role retains all 40 original swatches plus its six exact preset shades. Customize the reading window, seconds style, indices, 12/24-hour formatting, leading zero, motion, transfer marker, empty tracks, and four AOD arrangements independently.

The five optional fields support live steps and the user's goal, heart rate, battery, weather, calendar and local UTC offset. Use the corresponding native provider slot for alarms, stand goal or another complication; in the native editor choose **Choose complication** for the field and then select its provider. Unavailable data is marked --; no sample sensor data is used at runtime. The picker preview is a labelled design fixture generated from the supplied prototype.

WFF 2 and newer support all declared features. Native sweep uses 15 Hz requested cadence; actual displayed FPS depends on Wear OS. Minute movement uses a native angular animation beginning 360 ms before the boundary. The preview/host tools cannot establish device animation timing; first frame, wake and physical-device timing remain to be verified. AOD has a separate minute-rate time scene.

## Source and assets

- source/generate.py: canonical WFF and editor metadata.
- source/concept/studio.cjs: supplied original design program; unchanged.
- source/concept/native-assets.cjs: deterministic fixed chapter marks, apertures, window shapes and preview; no time-frame sequence.
- source/make_fonts.py: pinned Google Sans Flex subset fonts matching the concept's optical sizes, width, roundness and weight. Font-derived files remain SIL OFL.
- generate-assets.py: hash-bound generation using the catalogue's fetched font and pinned Node canvas dependency.

The source archive excludes generated resources. CI fetches the catalog-pinned font, runs npm ci in source/concept, and regenerates generated-assets.json resources. Run python source/generate.py after editing geometry; regenerate the manifest explicitly when reviewed artwork changes.

## Attribution

Original Axial concept by Axial contributors. Independent implementation by kerneldroid (sysrv64), GPL-3.0-or-later. The rotating-scale idea originates with Google Pixel Watch Concentric; Luka Kilic's Concentric was studied for behavior. No original Concentric XML or assets included. Original concept MIT copyright and Google Sans Flex SIL OFL notices retained in the catalogue's Licenses directory.

## Device acceptance

On the same watch/build, observe 12:34:58–12:35:01 and 12:59:58–13:00:01, then repeat after an AOD/wake transition. The rotating scales must move in the intended direction, labels remain upright and the transfer dot must not replay or skip. Select a native Flavor, then independently change each of the three color channels. Confirm picker/companion discoverability, actual frame cadence and provider availability on the device. The current Wearhyst transport exposes one RGB palette group at a time; Axial preserves all three in the native watch editor rather than merging them.
