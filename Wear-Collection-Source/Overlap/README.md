# Overlap

A round 24-hour city watch face. The long, hand-drawn numeral contours, the date
hierarchy, the two schedule lobes, the intersection and the moving outer
seconds light are ported from the supplied original concept rather than
redesigned. Home follows the device-local zone, with Tokyo, Dubai or London selectable as the other city.
The native editor exposes three five-role palettes, the comparison city and an
optional default-empty lower metric complication. The original low-power AOD
palette is fixed. Everything is resource-only; no services or network
permissions exist in the APK.

The times are IANA-localized, including London daylight saving. Blue and amber
describe the example 08:00–20:00 local calling hours in each city. Mint is their
intersection, not proof that a contact is available. The phone readout counts
down to the end of the shared window, or to the next opening. The London
transition-day geometry includes the preceding day's midnight spillover and
uses the current UK last-Sunday March/October rule for the next opening.
Unexpected civil-time offsets are withheld rather than silently misrepresented.
Both clocks remain native and correct if the platform zone database is current.
An unexpected future change to UK transition law requires a schedule rule
update. No contact/calendar or real user availability is queried.

## Rebuild

From this directory, with Node 24.24, Python 3.12, Pillow, and fontTools:

    npm ci --prefix source/concept --no-audit --no-fund
    python generate-assets.py
    python generate-assets.py --verify-only
    python source/generate.py
    python source/host-proof.py

OVERLAP_INTER, when supplied, is a path to the SHA-pinned original Inter
variable font. Otherwise source/fonts.py downloads the exact reviewed
immutable Google Fonts commit and verifies all bytes before generating a
renamed, small static subset. No downloaded fonts or generated images are
required in source distributions. The original outline/font provenance and
original reference URLs remain in source/concept; their MIT/OFL notices are
in licenses. Original port code and watch-face artwork are GPL-3.0-or-later;
the retained concept's copyright and permissive license are preserved.

The face declares WFF 4, because cross-zone numeric references and current
editor/complication behavior are essential. FastWWF must explicitly prove an
older profile before advertising it. Physical device and OEM picker rendering
remain external verification; the independent host reference renderer is not
a device screenshot.

## Geometry

The 480-unit concept coordinates are retained. Native WFF groups select only
the current outlined digit, dynamically fit the variable widths around the
center, and keep the original 176-unit optical clock center. All four supported
zone-offset graph masks plus the two London-transition spillover cases are
generated from the exact original sin^0.86 lobe equation. The 120 active
rim ticks follow the original 12-second decay and true second cursor. AOD
removes the seconds motion, card backing and fills while retaining schedule,
date, minute cursor and original thin numeral strokes. The optional
complication is hidden in AOD.

No generic fake data placeholder is rendered at runtime. An optional provider
is selected directly through Wear OS and remains empty until configured.

## Regional behavior
Local clock, date and first schedule now follow the watch timezone. Other city is a selectable IANA zone. Arbitrary fractional offsets and the date line are supported; exact authored graph masks are retained when they match. The schedule uses current offsets and is not a prediction across future DST transitions.
