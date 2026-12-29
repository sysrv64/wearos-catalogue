# Design geometry

The primary time, date and seconds rack all use the fixed horizontal center x=240. The hour mechanism uses pivot (240,253), a carrier radius of 124 and an exactly circular housing radius of 42; the rail radius is 149, tick tips at 179, labels at 198.5. The short pointer starts 3.5 units clear of the circle and ends at the tick tips. Nothing in the housing deforms as it moves.

Visual priority: full 73-unit-cap ivory HH:MM, sage carriage 43.5-unit-cap hour, cool-gray calibrated scale, low-emphasis date and seconds. Glyph height and actual ink width are both bounded from the outlines for every value. At extreme carrier states, the bottommost circle boundary remains y=295 while the main time begins below y=306. The label positions remain outside the carrier's maximal radial reach by approximately 32.5 units.

Use `previews/composition-160.png` for grayscale/color hierarchy and `previews/stress.png` for active/ambient at 00:00, 03:15, 06:30, 11:11, and 23:59. The earlier split HH/MM, irregular silhouette and high-chroma fill have been intentionally removed.
