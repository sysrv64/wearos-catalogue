# Runway

A native, resource-only Wear OS Watch Face Format port of the supplied Pip & Runway concept.

Read local 24-hour time, then glance at the current RUN or WALK phase with the remaining interval time. Each stripe represents a second, with the upcoming phase visible beyond the approaching luminous gate.

- **Active:** source-authored procedural perspective road, original athletic outlines, live native clock, exact lime/cyan phase and second countdown. The source-authored road ribbons and gate are sampled at 3 Hz, kept at full 480-unit rendering resolution and tightly cropped. Independent shared terrain, phase halo, horizon hue and foreground layers avoid duplicating full-screen buffers. The nine horizon hue states approximate the original continuous color blend. Sky opacity is calculated continuously. 247 unique road textures describe the 270 scheduled states. None contains clock numerals or fixed countdown text.
- **AOD:** the exact sparse road outline, calendar and thin numeral outlines, updated from system time and date; no animated road or interval.
- **Customization:** four native clock/text palettes; the original Run/Walk cues stay fixed to avoid ambiguity. Optional Wear OS complication (empty by default), hidden in AOD.
- **Scope:** interval cycle is anchored to local time modulo 90, exactly as original preview/scrub logic. This declarative face cannot reproduce the browser tap-to-start/pause elapsed session. It does not start, log, sense or alert for a workout. It is an interval visualization, not an exercise app.

The original visual study's CJS artwork and Inter path outlines are retained in `source/concept`. The port adds only independently clocked image layers and WFF expressions; no vendor resources or source code are included. Original MIT and Inter OFL licenses are retained; port and authored face assets are GPL-3.0-or-later. See centralized repository license index.

## Build

Use the catalogue CI environment (pinned Node, canvas 0.1.100 and Pillow). With dependencies already installed:

    python3 source/generate.py
    python3 generate-assets.py --proof-dir previews
    python3 generate-assets.py --verify-only

The tracked source/road-bounds.json is a verified, deterministic geometry index; it is retained as source input to the XML compiler. The asset manifest binds its SHA-256 and regeneration checks it before installing any image. The lean source intentionally excludes generated PNGs. No font download is needed to generate the native assets: supplied exact Inter outlines are retained, with OFL attribution. The original concept's type.py can rebuild the outlines separately.

`source/verity-contract.xml` checks phase, resource selection and time/date at boundaries. `source/host-proof.py` renders actual WFF XML through Verity, not screenshots of the HTML mockup. Run the catalogue verification pipeline for current host results and limits.
