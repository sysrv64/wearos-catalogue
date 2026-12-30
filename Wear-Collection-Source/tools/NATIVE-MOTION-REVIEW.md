# Native motion review (39 existing faces)

Baseline: catalogue commit `a7219d59db6f5b2c7df239f019da54860fd4981e`.
Pip and Runway were deliberately excluded from this review for removal.
The purpose of this pass is to reduce expression and layer work, not to
increase every refresh rate or claim a measured device FPS.

## WFF contract and design constraints

- [Native transforms and Animation](https://developer.android.com/reference/wear-os/wff/common/transform/animation)
  are available across WFF 2–5. A transform animation interpolates a changed
  target; its default authoring rate is 15 fps, not a guaranteed frame-present
  rate. A second-hand [Sweep](https://developer.android.com/reference/wear-os/wff/clock/sweep)
  is appropriate for the actual rotating hand represented by an image. It
  is not a general vector morph, and a hidden sweep must not be used to
  manipulate renderer scheduling.
- [Expressions](https://developer.android.com/training/wearables/wff/expressions)
  can update at the cadence of their data sources. Keep minute-only choice
  and integer-second dispatch independent of fractional seconds. In
  particular, references to other calculated properties are not a promise
  of cached or memoized computation.
- [Native groups](https://developer.android.com/reference/wear-os/wff/group/group)
  establish local coordinate space and transform their child geometry. A
  [PartDraw](https://developer.android.com/reference/wear-os/wff/group/part/draw/part-draw)
  accepts several drawing primitives, so plain adjacent opaque static draws
  with identical bounds can share one native PartDraw. Never merge alpha,
  tint, filtered or masked layers, references or transformed properties.
- [WFF version history](https://developer.android.com/training/wearables/wff/release-notes)
  maps WFF 2 through 5 to platform availability; newer versions add
  capabilities, not a universal FPS increase. No new version requirement
  is introduced by this pass. [Memory limits](https://developer.android.com/training/wearables/wff/memory-usage)
  remain separate from performance.

## Changes in this pass

| Face | Before → after | Proof / reason |
|---|---|---|
| Crosslight | Fractional-source expressions 321 → 166; fractional-source occurrences 950 → 340 | Integer-second sample dispatch; true fractional opacity, gradient and line geometry unchanged. At descending integral even-second boundaries the upper sample at alpha 255 is exactly the same opaque frame as the old lower sample. Exhaustive 120,000 fractional-second states. |
| Escapement | PartDraw 351 → 347 | Adjacent static opaque shapes batched, original carrier timing, moving numerals and sensor data unchanged. |
| Floret-Bloom | Expanded millisecond-read metric 13,177,592 → 120,776 (109×) | Algebraically equivalent old/new interpolant and angle folding; max observed radial error 6.11e-8 px over 18,498 comparisons. All 595 regenerated assets retain their original digests. |
| Ghost-Lap | PartDraw 801 → 795 | Opaque static native shapes batched, gait, pace and real steps unchanged. |
| Loupe | PartDraw 199 → 196 | Static markings batched; retain the already corrected 1 Hz shared rotating drum and precise lens geometry. |
| Lustre | Fractional-source expressions 64 → 4; 60 native animations | Only decorative active fan opacity: a 1 Hz next-sample target, native LINEAR duration 1 s at 15 fps. The mathematically ideal interpolation differs from the continuous source by less than 0.065/255 alpha; first target can lead by at most 7.09/255 alpha. At the 59:59→00:00 wrap the cyclic opacity remains continuous (cut 12 becomes cut 0 modulo 12). Initial base alpha is zero to avoid inactive fan flashes; if the renderer interpolates from base, the visible fan may fade in at cold wake. Actual runtime scheduling unmeasured. All hands and reflection remain on their original time phase, and AOD is unchanged. |
| Overlap | PartDraw 358 → 357 | Static shapes batched; moving cursor and illuminated trail geometry remain coupled. No extra texture. |
| Overtone | Fractional-source expressions 1,865 → 1,150; fractional-source occurrences 7,680 → 2,840 | Exact integral pose cell predicates only use SECOND. All fractional alpha and line geometry retained. Independent old/new pose-bank command comparison passes 122,610 states, all five palettes and source-over order. |
| Perch | 154 minute-plan guards → four outer phase guards plus minute-only dispatch | Every minute-plan branch retains its original predicate, order and motion. All 720 minute positions and phase boundary tests. CSS-like target easing cannot reproduce the synchronized hop/flight/wing/facing path. |
| Pleat | Native animation on 1 decorative element | Native LINEAR clockwise sparkle, 15 fps; each original target retained. One-second interpolation can visually trail the next target by up to 6° on this 48-unit non-time-bearing star; 59→00 rotates the short forward arc. Time-bearing numerals and 32 relief depth transforms unchanged. |
| Poise | Expanded millisecond-read metric 3,052,358 → 115,406 (26.4×) | Exact algebraic cancellation and direct interval dispatch; max observed geometry error 2.88e-9 px over 31,680 row comparisons, including boundaries/AOD. Existing semantic contract and assets unchanged. |
| Pli | PartDraw 10 → 8 | Static native shapes batched. The live companion scene is canonical XML, not the old manual-time generator. |
| Shear | Transform 954 → 360; fractional-source expressions 533 → 57 | Share the minute numeral coordinate transform across all digit and palette choices. Original movement remains upright and the synchronized coupled mask/slide formulas unchanged. Coordinate comparison across all 60 minutes, transition edges and AOD. |
| Sunshift | PartDraw 171 → 82 | Opaque static markings batched. Solar geometry, sensor readings, location handling, and shadow angles unchanged. |
| Turnpoint | PartDraw 2,583 → 1,154 | Static ticks, scale, simple markings batched without changing primitive order. Existing updated live-data companion XML remains canonical. No change to true route state, current clock or pointer alignment. |

Across the 39 retained source trees the conservative expanded millisecond-read metric
falls from 16,308,757 to 306,073 (approximately 53×). This sums all branches
without memoization; it is not a runtime operation or FPS count.

The batching proof expands every eligible batch into the original ordered
shape commands and compares it with the baseline; all seven batched faces
match exactly, including values, shape styles, relative coordinate spaces
and every nonbatched node. This is scene-command equivalence, not a claim of
pixel-level OEM rasterizer equivalence. Native frame cadence, AOD luminance,
power and end-to-end latency require the paired watch and real traces.

## Other existing faces individually inspected

| Face | Decision |
|---|---|
| Capstan | Preserve the preceding real-device optimization: scalar route selection, rotational symmetry, batched ticks and bounded-error perforations. Corrected the raw-angle midpoint used for the upright calendar wheel: use the normalized belt angle instead of the unwrapped average. Independent 172,800 active/ambient center comparisons passed; no extra high-rate expression was introduced. |
| Carry | Exact-authored brief teeth transition and 1 Hz resting teeth were previously optimized. Target interpolation cannot reproduce the discontinuous mechanical rollover without separately proving it. |
| Daylight | Sunrise/sunset interval position derives from real local astronomical/day data, not a cyclic animation. Leave native day-dependent geometry intact. |
| Detent | Gear snap, pawl and oscillating balance have specific fractional timing; true-time hands remain analytical. No blind interpolation of oscillatory or modulo-reset motion. |
| Downlink | Source orbit/globe sequence plus native real-time updates. No equivalent native rigid rotation for the complex authored layers. |
| Duet | Device/IANA civil-time readouts and conditional split minute; no unnecessary sub-second animation. |
| Floret | Discrete asymmetric petal morph/masks and hour-label clearance logic. Native rotation or uniform scaling cannot reproduce the contour bank. |
| Flux | Existing native Animation on the moving beads and hands; do not replace its authored easing or add a global FPS setting. |
| Folio | Integer-second calendar-track bead and partial-arc reset; an ordinary angular interpolation across the reset would traverse the wrong arc. |
| HighPass | Preserve prior quantized interpolation of phase, bounded ridge trail and 1 Hz hand work. The shape-dependent path and reversal fade are not a native rigid transform. |
| Hopper | Preserve prior measured optimization: adaptive sampled paths with low-rate reference and guard; avoid reverting its source-derived collision/contact motion. |
| Ink | Preserve subframe-first dispatch and 1 Hz resting branches; sampled ink stroke morph is not representable as a native uniform transform. |
| Inlay | Synchronized contour transition and badge travel have explicit phase/clearance constraints. A simple easing target would desynchronize parts; examine actual dependency costs separately. |
| Mitosis | Second-indexed changing cell contours and labels; direct rigid rotation cannot recreate the original membranes. |
| Nodal | Already uses native Animation for seconds tracer/rosette. Keep true time and existing native easing. |
| Orbit | Current authored step marker and line are simple native geometry; switching to image-based Sweep would require raster conversion and new phase/ordering proof. |
| Passage | Live context data changes only when fresh data exists; do not invent continuous movement or fabricate route progress. |
| Peek | Discrete source masks preserve its authored eyes/tail shape changes. Native rotation/scale not equivalent. |
| Pluck | Preserve previous agent's bounded-flat trigonometric formula and sampled lift, avoid untested continuous interpolation of reed dynamics. |
| Raster | Analytic scan chord endpoints, coupled masks and abrupt minute rollover. Ordinary independent transforms do not preserve the crossing geometry at rollover. |
| Skyfold | Exact cosine fold timing and weather-related rain conditions; previous shared-rain scene preserved. A single native translation cannot represent clipped weather trajectories and fold visibility. |
| Sling | Seconds bead follows an adaptive nonlinear bridge or rim; native full-circle sweep cannot represent both coupled paths. |
| Phaseclasp | Preserve exact previous optimization of cropped field assets, quarter-second rollover and time-sensitive clearance. |
| Vernier | Minute-index logical scale and wrap, not a continuous seconds animation; don't change the time semantics. |

## Verification

Run `python Wear-Collection-Source/tools/test_native_motion.py`, the
existing face-specific host proof suites and the official Google WFF
validator. Nine native-motion source tests cover static-draw batching guardrails and
idempotence, crosslight opaque-frame weights, Perch minute-plan selection,
Shear coordinates, Overtone phase predicates, Lustre mathematical easing,
and Pleat decorative native rollover. The official WFF4 schema validator
accepted all 15 changed canonical faces (the Bloom/Poise native schema checks also passed WFF5). Asset bytes, generated picker
previews, configuration values, licences, provenance and slot definitions
were not altered by this pass.

The patched Verity scene check, at 64 requested scenarios per face, produced
zero ERROR and zero WARNING findings on all 15 changed faces before and after.
It still reports INCOMPLETE (explicit coverage/device limitations: 4,877 BLOCKED
before, 4,867 after). The added native animation timing cannot be confirmed by
the host renderer; that requires on-watch evidence.

Do not infer smoothness from direct/transitive expression counts, XML size,
accepted schema or host proof. For the actual GW7 and Wear OS 7 emulator
compare matched active workloads, FPS/frame-present intervals and CPU
under the same brightness, palette, complications, second/animation setting,
and thermal conditions, including first wake, minute/hour wrap, and AOD.
Test 15 fps native requests before considering a higher frequency. Report
actual delivered cadence and skip counts, not a target frequency as a
measurement.
