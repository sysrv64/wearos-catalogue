# Wear OS Catalogue

An independent, open-source collection of 42 original Wear OS watch faces,
designed by **kerneldroid (sysrv64)** and contributors. Explore expressive,
minimal, scientific, nature-inspired and classic dials with AOD, palettes,
native motion and customizable data where the design allows.

![Watch face gallery](docs/gallery.webp)

The gallery is generated from the actual catalogue previews by style. The
transparent WebP is refreshed by the **Refresh the watch-face gallery** workflow.
Run it on the default branch to update the README image; disable its commit
option to download a preview artifact only.

## Compatibility

- Resource-only Watch Face Format (WFF); all 42 faces validate for WFF4 and WFF5. Axial is authored in WFF2.
- Target-specific WFF2/3 variants where verified. Incompatible faces are not
  silently forced onto older watches.
- 467 palette choices, 33 native RGB-configurable faces and 80 optional data
  slots. Some authored artwork palettes cannot be arbitrarily recolored.

Use **Wearhyst**, the separate Android manager and toolkit, to browse, customize,
build and install compatible watch faces. The signed catalogue can update
independently of the manager.

## Build and verify

Each face includes its own editable source, metadata and asset generator.
Fonts and generated artwork are materialized during the build, not stored as
bulk binaries in the source repository.

    python -m pip install --no-deps -r ci/requirements.txt
    python ci/bootstrap.py --out /path/to/wear-tools
    bash ci/generate-local.sh /path/to/wear-tools /path/to/generated
    bash ci/build.sh /path/to/wear-tools /path/to/verification

See the [source projects](Wear-Collection-Source/README.md),
[publisher instructions](publisher/README.md). Host checks do not replace
testing on a physical watch.

## Contribute

Original watch faces and improvements are welcome. Include editable source,
active and ambient previews, appropriate credit and verified compatibility.
Open an [issue](https://github.com/sysrv64/wearos-catalogue/issues/new/choose) or a pull request using the provided
templates. Do not commit generated bulk assets, APKs or signing keys.

## License

Original watch face designs, source and authored resources: **GPL-3.0-or-later**.
Independent publisher and generic tooling: **Apache-2.0**.
Third-party fonts and components retain their own licenses.
See [Licenses](Licenses/README.md) and [credits](Licenses/CREDITS.md).
