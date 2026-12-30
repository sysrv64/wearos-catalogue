# Capstan

An independently designed three-wheel time display. The original visual
study is summarized in `source/concept/REFERENCES.md`. The larger pale
wheel is the hour in 24-hour format; the smaller colored wheel is the minute.
The third wheel carries the actual local weekday and date. A traveling bead
marks seconds along the elastic belt, passing sixty equally spaced marks.

The native port implements the original transmission and convex tangent route,
including all four route topologies, source clearance, angular wheel positions,
retreat near convergence and calendar movement at opposition. Belt fill is the
union of analytic support discs, tangent strips and central triangle; its border
and perforations use the original tangent/arc lengths. The primary numerals,
weekday and date masks are generated from the original code-defined figures and
cached OFL outlines. The five palette colors can be edited; the optional provider
at the bottom normally stays empty and appears only when the moving wheels leave
it clear, so the original date and time remain readable. AOD freezes the wheels
at the current minute and shows outline numerals and subdued marks; no seconds.

## Source and builds

- `source/generate.py` builds the native resource-only WFF4 XML from analytic
  equations. No code runs on the watch.
- `source/concept/studio.cjs` is the original master renderer. The MIT source
  and original `REFERENCES.md` and README are retained for attribution.
- `source/concept/native-assets.cjs` regenerates the native transparent figures,
  calendar masks, triangle masks and picker rendering. Node 24 and pinned
  `@napi-rs/canvas` 0.1.100 are required. Cached font outlines remove the need
  for proprietary fonts or network downloads when building this face.
- `generate-assets.py` verifies pixel hashes and regenerates assets atomically.
- `source/verity-contract.xml` is the declarative native state contract; its
  source-derived numerical fixtures can be inspected in
  `source/concept/contract-fixtures.cjs`.

The native port and resource generators are GPL-3.0-or-later. Retained original
concept code and artwork are MIT, as specified in its original licence; GPL
redistribution of this combined derivative retains that notice. Doto and
Space Mono outline sources are SIL OFL 1.1, notices retained in `licenses/`.
The original study reports no proprietary reference fonts or vendor graphics redistributed.

Run the catalogue verification pipeline for current host results and limits. Original concept
previews are not Galaxy Watch screenshots, and physical retesting is required.
