# Headroom

Production port of the approved Headroom R2. The continuous curved upper panel,
fixed-cell 24-hour time, low-charge accent, three rounded readings, and calendar
cap are retained. WFF 2 supports Wear OS 5+; WFF 2–5 schema compatibility is
verified separately from hardware rendering.

## Data and motion

- Native watch time, date, charge, steps, pulse and weather. Three metric slots
  can use another selected provider; empty reverts to the built-in reading.
- The right calendar badge requests Wearhyst's calendar-only Window provider.
  It uses the provider's actual target, bounded seconds and START/END state.
  Under one hour, four native arcs and a cursor visualize each quarter; the
  final minute displays seconds. Longer waits use hours/minutes. Missing or
  unsupported input is explicit, never a guessed meeting or navigation ETA.
- The independent NEXT_EVENT provider at the bottom-left calendar icon supplies
  its actual title/text. Select Middle display → Calendar detail in the native
  editor to show those details in the central panel. It is not necessarily the
  same event as the countdown provider. WFF does not expose arbitrary local
  tap-toggle state; tapping opens the selected complication app instead.
- Motion is native, bounded 180 ms/15 fps interpolation for the active range
  cursor and arcs, not a guaranteed device frame rate. No millisecond or rapid
  wall-clock expression is used. AOD is minute-only.

Six original palettes plus Glacier and Lemon are native Flavors, each binding
two independently editable five-role color groups (the WFF per-group limit).
The default outline AOD maintains the exact R2 character geometry while
reducing the lit area. Original solid R2 AOD remains an explicit native choice:
it exceeds the project's 15% host lit-area policy in representative scenarios,
which is not a battery or power measurement. No active geometry was changed
for this policy.

The picker art is a deterministic, newly authored sample fixture: see
`source/preview-fixture.json`. It is not live watch or calendar data. Source
build generates masks and the OFL label font locally from the pinned catalogue
font; no bulk rendering artifacts or credentials are committed.

## Build & verification

Install the pinned Node dependency with npm ci in source/, then invoke the
catalogue build/CI. `generate-assets.py` checks the authored hashes before
publishing generated files. `source/compile_wff.py` authors the native XML;
`source/test-port.py` and `source/verity-contract.xml` check the port.
Physical watch/provider timing, animation cadence, native picker and
Android/OEM text shaping still require device testing.

GPL-3.0-or-later production port. The retained approved MIT concept and
OFL-1.1 glyph/font sources have full credits and notices in Licenses.
