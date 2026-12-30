# Licenses

Original watch faces and authored assets: **kerneldroid (sysrv64)** and contributors. Third-party licenses and ownership are unchanged.

This is a multi-license repository; independent modules have different licenses.

| Scope | SPDX license identifier |
|---|---|
| Original watch face definitions, authored artwork and resources, face-specific generators, authoring sources in Wear-Collection-Source/ | GPL-3.0-or-later |
| Original generic verification and publisher tooling in ci/, publisher/ and .github/workflows/ | Apache-2.0 |
| Independent Wearhyst collection/installer application (separate repository) | Apache-2.0 |
| Third-party fonts, icons, source dependencies and their notices | Their original licenses; not relicensed |

The full license texts are [GNU GPL version 3](GPL-3.0.txt) and [Apache License 2.0](Apache-2.0.txt). The watch faces are expressly licensed under GPL version 3 **or any later version**, not GPL-3.0-only. This grant applies to original work controlled by the Wear Collection copyright holders, not third-party fonts, Material Symbols, or other third-party components.

Original third-party license files, mandatory attribution notices and trademark notes remain in the mirrored Wear-Collection-Source/ directory here; optional commercial design-study references in first-party contextual prose have been neutralized with an editorial note; index.json records their original paths and SHA-256. CI restores the indexed files into the build copy and packages the applicable notices and GPL terms with each face. The font downloads are pinned in Wear-Collection-Source/fonts.lock.json.

Keep the independent Apache-licensed installer toolkit (separate repository) separate from the GPL-licensed face packages. When distributing the faces in object/APK form, supply the applicable GPL notices and corresponding source as required; the source-generating scripts are part of that source. The separation of an independent installer from the separate faces is intentional. This map is not a replacement for the actual license texts.

Canonical identifiers: https://spdx.org/licenses/GPL-3.0-or-later.html and https://spdx.org/licenses/Apache-2.0.html.

For each original face concept and its preserved source acknowledgements, see [Original concept credits](CREDITS.md). Historical prototype licensing statements are retained; optional commercial design-reference prose is editorially neutralized without removing actual authorship or licence notices; the current GPL-3.0-or-later grant above governs the original authored works.

The original extensionless concept MIT license archive names are retained verbatim for provenance. The corresponding build-copy paths for Hopper, Pluck, Overlap and Lustre carry a `.txt` suffix so the resource-only package allowlist accepts those license texts; their bytes and digests are unchanged.
