# Floret Bloom

A faithful port of the second, independently authored Floret concept. The
original twelve-petal wave face is a separate catalogue entry; this flower
instead grows from one drop to twelve petals.

The dark hour hand aligns with the long lobe, while the warm minute hand and
small four-point seconds spark track actual time. The 1.16-second shape morph
uses 48 intervals sampled directly from the original polar cubic geometry;
hand angles and the spark follow native continuous WFF transforms. The spark's
40-segment radial interpolant uses one folded half-lobe coordinate; each
interval selects its hour-specific static line coefficients before evaluation.
The previous double lookup and repeated elapsed-time dependencies have been
removed, without resampling the contour or changing the morph timing. Ambient
uses the original stationary outline and no seconds. Eight native palettes
include all four supplied palettes. Two optional provider slots replace dots
only when populated; the default-empty state keeps the original silhouette.

Run `npm ci` in `source/concept` and then `python3 generate-assets.py` from this
folder. The source contains the unmodified original geometry and its OFL glyph
outlines, with the original MIT notice retained. Generated resources and
source-derived preview renders are verified against `generated-assets.json`.
No pre-generated bitmap backgrounds or font binaries are needed in source.
Run `node source/concept/motion-reference-test.cjs` to compare the actual
generated reference expressions against the previous interpolant across all
12 lobe counts, static and animated states, and hour boundaries. This is a
numerical host check, not a device animation-performance measurement.

Original artwork and port: kerneldroid (sysrv64), GPL-3.0-or-later.
The imported MIT concept notice is retained; Google Sans Flex glyph outlines
are SIL OFL 1.1. No affiliation with Google. Host-render evidence is not
physical-watch evidence.
