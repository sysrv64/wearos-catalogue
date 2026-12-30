# Motion authoring and regression gate

A steady display cadence matters more than requesting a high animation rate.
Source-based checks are an early warning, not a device benchmark.

## Native first, without changing the design

- Select the slowest correct data source. A millisecond expression still
  depends on the millisecond clock after rounding or quantization.
- Use native analog hands and Sweep for genuine clock hands when the visual
  contract permits it. For decorative rigid transformations, use native
  Transform + Animation rather than expanding a path into per-subframe branches.
  Check phase at start, wake, 59–00 rollover, and minute/hour transitions.
  Native interpolation approaches a newly sampled target over time; it is not
  automatically equivalent to an analytic clock trajectory.
- Prefer one rigid Group transform over repeating the same translation/rotation
  on every child. Keep static artwork and text out of the subsecond hot path.
- Treat Reference as a named source, not a guaranteed memoization mechanism.
  Repeated diamond-shaped dependencies can multiply the evaluation work.
- Use bounded native animation rates (the WFF Animation default is 15 fps).
  Neither the requested rate nor display refresh establishes delivered frames.
- Preserve AOD, functional data, palette/slot behavior, and all existing
  performance fixes. Do not add dummy/offscreen animation to force refresh.

## Source guard

`Wear-Collection-Source/tools/motion_budget.py` counts scene nodes,
millisecond-source-dependent expressions, direct and conservatively expanded
millisecond reads, and the largest expression carrying source tokens. The
expansion sums all possible source branches without memoization; a platform
renderer may skip inactive branches or cache values. These figures are **not**
CPU percentages, operation counts per displayed frame, memory, or FPS.

The checked-in budget binds the face inventory and makes expansions explicit.
CI refuses a rise in any reviewed budget. A reviewed new face or intentional
tradeoff requires an updated snapshot and an explanation; never update the
budget just to make CI green. To inspect a proposed snapshot:

```sh
python Wear-Collection-Source/tools/motion_budget.py --snapshot
```

Validate the actual XML with the official WFF validator for each supported
version, and run the generation, APK memory and Verity checks. If a target
requires an unsupported native component, do not advertise it as verified.

## Runtime comparison

For a physical watch or representative emulator, use the same device, firmware,
configuration, brightness, ambient state and power/thermal conditions. Compare
the release before/after over at least three repeated intervals including
minute rollover, wake/AOD and the face's busiest animation. Record actual
displayed unique updates using the relevant renderer layer or a sufficiently
fast external recording, frame-interval distribution and skips, CPU, and memory.
Panel refresh rate and video-container FPS alone are not a measurement of the
watch face's motion. A host renderer or XML validator is not device certification.

Primary documentation:

- [Expression reevaluation](https://developer.android.com/training/wearables/wff/expressions)
- [Transform Animation](https://developer.android.com/reference/wear-os/wff/common/transform/animation)
- [Second-hand Sweep](https://developer.android.com/reference/wear-os/wff/clock/sweep)
- [WFF memory usage](https://developer.android.com/training/wearables/wff/memory-usage)
- [Official WFF toolchain](https://github.com/google/watchface)
