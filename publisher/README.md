# Catalogue publication (local or optional CI)

The raw publisher (publish_catalogue.py) produces a deterministic index.json, index.sha256, per-face preview PNGs and resource-only raw ZIPs. The separate wearhyst.py step links resources and signs a WHC catalogue for the Wearhyst manager. Neither step installs a watch face or deploys a host. The app can retrieve the signed WHC from a trusted HTTPS host.

The compiled images and fonts remain out of this source repository. Generate them from their original per-face scripts first:

```sh
bash ci/generate-local.sh /path/to/wear-tools /path/to/new-generated
python publisher/publish_catalogue.py /path/to/new-generated /path/to/new-published --compatibility publisher/compatibility.json
```

The compatibility report is bound to the SHA-256 of every exact source WFF XML. Update it using the actual official validation pipeline from the separate Wearhyst repository when changing the source or compiler. Never manually claim a profile is verified based only on its number. Publication refuses stale reports, unknown IDs, unsafe paths, malformed metadata, oversized entries, duplicate packages, missing source links and invalid PNGs.

The release output is not a source checkout. Host it as a versioned release, and provide the corresponding full face source and licenses as GPL requires. The manager verifies the WHC signature and authenticated object hashes against its trusted catalogue key. A standalone index.sha256 from the same untrusted host proves integrity, not authenticity.

Original face artwork and source use GPL-3.0-or-later; this generic publisher uses Apache-2.0.

### Optional coordinated image optimization before linkage (Tuck)

The authoring and generated proof remain unchanged. With the sibling Wearhyst
repository available, build the trusted Tuck JVM CLI and pass its classpath
(JAR + Kotlin stdlib) as WEARHYST_TUCK_CLASSPATH to ci/build.sh or
publisher/build-wearhyst.sh. Set WEARHYST_WEBP_DIR only for a separately
installed, trusted cwebp/dwebp pair to permit exact, static lossless WebP; with
no such directory the optimizer uses PNG-only. No codec download occurs during
optimization. Google publishes official executables at
https://developers.google.com/speed/webp/docs/precompiled. Use pinned hashes in
your own toolchain. The standalone catalogue CI still builds unoptimized when
the separate tool is not supplied.

The pipeline validates original/output SHA-256, full RGBA including transparent
RGB, PNG ancillary metadata, static VP8L framing, and raw plus ZIP DEFLATE
savings. It preserves picker bytes and resource basenames. In an isolated
generated copy it updates the generated asset path manifest after proving the
same pixel digest, then checks the catalogue and validates actual optimized
APKs before constructing the linked and signed WHC. Both publish_catalogue.py
and wearhyst.py must consume that exact same tree; mismatched bundle files or
previews cause an error prior to AAPT2. This transformation does not rewrite
authored resources or WFF XML, or establish device/OEM visual certification.

Repository CI variables WEARHYST_TOOLKIT_REPO (owner/repository) and
WEARHYST_TOOLKIT_REF (immutable 40-character commit SHA) must be configured
together. The workflow checks out that exact revision without persisting
credentials, compiles Tuck with its pinned Kotlin bootstrap and exports its
classpath to the generated-resource pipeline. Optional WEARHYST_EXACT_WEBP=true
enables official Linux x86-64 WebP 1.6.0 binaries after the archive SHA-256
1c5ffab71efecefa0e3c23516c3a3a1dccb45cc310ae1095c6f14ae268e38067 matches.
If neither toolkit variable is configured, compilation retains the authored
resources and logs why. Without WebP opt-in, Tuck uses verified PNG-only mode.
The optimized APKs and receipt are available in the CI test artifact.

When Tuck is used, the independently validated stage emits `tuck-proof.tsv`.
It starts with `TUCK1` and newline, then lexically sorted changed-only rows
with eight tab-separated columns:
face ID, original relative resource path, output relative resource path,
original SHA-256, output SHA-256, original bytes, output bytes, and straight
RGBA SHA-256. The publisher checks the actual replacement bytes/path against
the raw bundle and linked resource tree and includes the proof as a signed WHC
object. Old unoptimized catalogues omit it; an optimizer report without the
independently checked proof is refused. Original source resources are needed
to independently re-run the full equality proof.

The WebP host classpath must also include the exact direct decoder used by
Verity (TwelveMonkeys 3.15.3, pinned by toolkit bootstrap and imageio.sha256).
Tuck independently compares that decoder's result as well as dwebp and the
strict PNG decoder. A visible/hidden RGBA mismatch retains PNG, even when the
native codec roundtrip succeeds. The CI exports the six verified decoder jars
alongside Tuck/Kotlin stdlib.


## Dynamic manager metadata (WHS1/WHD1)

The authoring catalogue's `style_groups` defines arbitrary group IDs and
English/Russian/Chinese labels. Each face entry lists its own `styles` IDs;
a face may occur in multiple groups or have none. Add new groups and membership
in `Wear-Collection-Source/catalog.json`. The manager needs no hardcoded style
updates. The neutral All filter remains local and cannot be redefined.

`wearhyst.py` validates membership against the exact published index and
encodes nonempty groups as `styles.tsv` (WHS1). The signed `descriptions.tsv`
(WHD1) similarly contains the existing original English face summaries.
Both files are SHA-256-bound by the WHC1 signature. Legacy signed WHCs without
these extensions retain full face compatibility with the neutral All filter.
Do not inject metadata from unchecked GitHub release JSON or unrelated assets.
