# Catalogue wire profile v1

The publisher outputs UTF-8 JSON with sorted object keys, no insignificant spacing, a final LF, and sorted unique face IDs. Root keys: schema (integer 1), format ("wearos-catalogue-raw-v1"), faces (nonempty array, max 256).

Each face contains exactly: id, name, package_id, version_code, version_name, declared_wff, min_sdk, target_sdk, manifest_sha256, watchface_sha256, compatibility, bundle, preview. Bundle has path, sha256, bytes, entries, uncompressed_bytes. Preview has path, sha256, bytes, width, height, mime ("image/png"). Paths are exactly bundles/ID.zip and previews/ID.png. IDs are lowercase ASCII letters/digits with single hyphen separators. All SHA values are lowercase 64-character hex.

Compatibility records are ordered by target WFF version, unique, with wff_version (2–5), api_level (34–37 respectively), status, reason and optional output_sha256. Status is one of verified_exact, verified_degraded, unsupported, unverified. Verified records must have a digest. Omitted target records imply unverified. A verified_degraded profile is available only as its explicitly described and verified degraded variant; unsupported and unverified profiles are not admitted.

The raw index must be authenticated using an externally trusted SHA pin or the signed WHC object table, not merely its adjacent digest sidecar. The index in turn pins downloaded artifacts, raw manifest, native XML and embedded picker bytes. Optional source-bound profile data is covered by bundle digest and must reference watchface_sha256 in its header.

Raw archive profile: classic single-disk ZIP, local headers from byte zero, central directory immediately following last entry, then an uncommented EOCD at exact file end. All entries are regular Unix 0644 files (made-by 3, version 20); timestamps 1980-01-01; no extra fields, data descriptors, encryption, ZIP64, non-ASCII names, duplicate/case-conflicting names or file/directory collisions. Methods stored and raw DEFLATE are accepted; producer uses DEFLATE level 9. Local and central name, CRC, compression metadata, sizes and flags must match; offsets must form contiguous, sorted order. No extraction to filesystem occurs.

Allowed roots: AndroidManifest.xml; res/raw|xml|font|drawable|drawable-nodpi|values(-locale) with known file formats; assets/NOTICE.txt; assets/licenses/ textual legal files; reserved assets/fastwwf-profile.tsv. Required native XML, picker info and preview, GPL terms and collection notice must exist. Reserved profile may be injected only from declarative source path compatibility/fastwwf-profile.tsv after exact source fingerprint validation. Its first line is FASTWWF_PROFILE TAB 1 TAB sourceSHA TAB standard-base64 UTF8 name; core validates the rule operations and source inventory before lowering.

The compiler must never link the internal profile data into the final APK. This transport protocol does not convey a signature authority or permit use of an unverified compatibility target.
