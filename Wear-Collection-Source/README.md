# Watch face source catalogue

The catalogue contains 42 independently authored native Watch Face Format
projects. WFF4 and WFF5 pass the official schema for every face; FastWWF
admits 148 of 168 WFF2–5 profiles (112 exact and 36 explicitly degraded).
Unsupported profiles are not advertised. See [compatibility.json](../publisher/compatibility.json)
for the source-bound compatibility result.

Each face has its own directory with editable WFF XML, authoring code,
metadata, asset manifest and generation entrypoint. The original concept
material and authoring inputs are preserved. Generated raster assets and
font binaries are restored in a disposable build copy and verified against
their pixel or binary hashes. Applicable licenses are restored from the
centralized [Licenses](../Licenses/README.md) directory.

## Build and verification

Use the pinned bootstrap and generation instructions in the
[repository README](../README.md). Run
the source checks before generating assets:

```sh
python3 Wear-Collection-Source/tools/check-catalog.py
bash ci/test-source.sh /path/to/wear-tools
bash ci/generate-local.sh /path/to/wear-tools /path/to/new-generated
```

The generated directory contains the source projects and resource files
ready for local build and official validation; it is not the signed
catalogue itself. For a resource-only native WFF test build, run its `build.py`
with the pinned Android platform, build tools and official validator and
memory evaluator. Select face IDs or folder names to build a subset.
Supply a local test keystore outside the repository if signing is needed.
Do not commit private signing material.

The [publisher](../publisher/README.md) builds the transport catalogue.
The separate Wearhyst manager uses FastWWF, Awa, Tuck and Verity to select,
build, optimize and verify a supported per-watch face package. It does
not combine all faces into one APK.

## Data and customization

Use the watch's native editor (long-press the dial, then Edit) to change
supported palettes and select compatible complication providers. Empty
slots intentionally preserve the default design; disabled or unavailable
data remains empty or displays an unavailable state.

Some faces offer true editable native RGB roles; others use authored
colorways where recoloring would distort the artwork. The 80 optional
data slots depend on provider availability, permissions and update
cadence. Ghost Lap uses live steps and goal pace, Pli models a repeating
deadline rather than an alarm, and Sunshift models a selected
representative city rather than GPS-based solar positioning.

## Source metadata

- [catalog.json](catalog.json): face IDs, names and source paths.
- [EDITOR-CATALOG.json](EDITOR-CATALOG.json): editor settings and options.
- [COMPLICATION-CATALOG.json](COMPLICATION-CATALOG.json): native slot IDs,
  bounds, supported data types and default policies.
- Per-face `face.json`: design description and generation metadata.
- [Palette authoring](tools/PALETTE-EXPANSION.md): supported native and
  authored color customization.

## Test limits and licensing

Run the official validation pipeline to produce current schema, host-render,
asset and memory results. Reports are build artifacts, not committed source.
No host test establishes
physical-watch rendering, FPS, battery life, sensor or editor behavior.

Original authored watch faces and resources are GPL-3.0-or-later.
Third-party fonts, original imported concept notices and other material
retain their applicable licenses. See [Licenses](../Licenses/README.md).

## Catalogue picker fixtures

`preview-fixtures.json` records distinct deterministic demo times and supported
data inputs for the authored picker artwork. These values are synthetic and
never use an owner's device readings. Each face's existing renderer produces
its actual PNG; the corresponding WFF `PREVIEW_TIME` and generated preview
digest are pinned together. Optional empty complications are not populated
just for a gallery image. Source QA and AOD compatibility proofs retain their
own explicit scenarios. Run `python3 tools/test_preview_fixtures.py` to verify
the fixture inventory, time metadata and, if generated, the PNG hashes.
