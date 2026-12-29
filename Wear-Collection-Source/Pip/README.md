# Pip

An original sea-otter companion for round Wear OS displays. Read 24-hour
local time across the upper arc. Pip holds a glowing pearl, tosses it from
the right at second 57.3, flashes at the clock's lower colon dot when the
minute changes, and catches it from the left by second 2.7.

## Native implementation

The supplied concept's procedural hair, water, eyes, pearl and custom digit
strokes are rasterized into small independent assets using the unmodified
original source geometry. Native WFF transforms implement continuous
clock-driven head sway, body bob, pupil tracking, blinking, paw motion,
pearl path, changeover flare, five expanding ripples and twenty-two
fireflies. The fine lower water ripples are forty 480×80 strips from the
original waveform, crossfaded instead of stacking full-screen video
frames. No executable runtime code, images fetched at runtime or sensor
simulation are required.

Ambient is a separate, sparse sleeping-otter outline with outline digits and
pearl matching the supplied source. It does not draw the animated scene.
The time always stays live, including the optional still setting. The
browser-only tap-to-demo and slider are not represented as native watch
actions. A small optional upper complication supports short text or monochrome icon,
in the space below the colon. EMPTY is the default, so the original artwork
is unmodified. It is hidden during the toss and in ambient.

Native clock colour options: Pearl (original), Moonlight and Mint. Each
declares active digit and colon colours and corresponding ambient roles.
The original golden pearl/otter artwork is preserved. Motion can be
animated (original) or still (reduced motion). No FPS guarantee is made;
actual wearable compositor cadence and power use require device testing.

## Reproduce

Install the pinned package under `source/concept/` using `npm ci`,
or use the collection's shared pinned canvas installation. With Node
20+ and Pillow available:

    python3 generate-assets.py
    python3 generate-assets.py --verify-only

The generator builds assets in an isolated directory, checks the canonical
WFF XML byte-for-byte against `source/compile_wff.py`, validates every
generated RGBA digest, then atomically installs assets and previews.
`source/contract_fixtures.py` emits independent expected-pose assertions
to the Verity semantic contract. The supplied concept renderer is retained
in `source/concept/studio.cjs`, with a small export adapter appended for
native raster generation.

All production authored resources and native code are GPL-3.0-or-later;
the historical MIT and SIL OFL notices and visual-reference attributions
are retained. See the collection's separate Licenses folder.
