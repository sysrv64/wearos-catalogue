# Pip — original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive: Pip-Runway-Concepts.zip. Our native port and original authored face resources are GPL-3.0-or-later. Historical MIT and OFL notices retained. The supplied concept README follows verbatim.

# Pip & Runway

Two independent digital watch concepts for round screens. Open either HTML file directly in a modern browser. Both work offline. The code draws the artwork and the ten clock numerals in each style. The images have no generated photographic layers.

## Pip

Read the four cream numerals along the upper arc. Every minute, the otter lifts a pearl into the lower dot of the colon, closes its eyes during the flash and catches the pearl on the other side. Its eyes, head, paws, pearl and water animate separately. The render builds the fur from seeded curved hair strokes and caches static layers. This may take a moment on first open.

Tap Pip in the active preview to jump to the toss. The preview will continue from that time. Press Live to switch back to the local clock. In the ambient version Pip sleeps and the motion is removed.

## Runway

The two pairs of tall numerals are the local hour and minute. The small row shows the current interval and its time left. The road represents about twenty upcoming seconds. Traverse one stripe per second. The bright gate crosses the chevrons exactly when the displayed phase changes. Lime is a 60-second run, cyan is a 30-second walk. The labels and hand-drawn icons provide a second cue in addition to colour.

Tap the road or select Live to start a new interval session at the current local time. Pause freezes the interval and Play resumes it. The demo starts near the end of a run to show the changeover. Preview and scrub modes use the displayed seconds since midnight modulo 90 as the example session time. The ambient drawing shows the day and date in place of the interval and suppresses the moving road. This is a visual prototype. It does not log activity, read sensors or schedule notifications.

## Both players

- Demo plays a 15-second example. Reduced-motion preferences start the player paused.
- Drag vertically across the active face to scrub one minute. The slider sets the time of day.
- With the dial focused, Space toggles playback. The up and down arrow keys change time by one second, or a minute in ambient mode.
- Always on switches to a minute-aligned proof. The preview date is 29 December 2026. Live uses the local browser date.
- The sources are rendering references, not installable APK, WFF or Xiaomi packages. Power use and frame rate on a physical watch have not been measured.

## Build and port

Pip/ and Runway/ each contain face.json, a self-contained HTML player, three PNGs with transparent corners at 2400 × 2400, and a silent 1080 × 1080 H.264 film at 60 fps. The common 480-unit renderer lives in source/studio.cjs. It exposes draw(context, size, state). The face field selects Pip or Runway. The time field is local seconds since midnight. Set ambient for the low-detail drawing. For Runway supply session as elapsed seconds. The interval helper determines the current phase.

Use Node.js 20+ with npm. In source/ run the following commands.

    npm install
    npm run build
    npm run movies

The video exporter requires FFmpeg with libx264. To build just one film run node export.cjs Runway --video or node export.cjs Pip --video. The tests check the full 24-hour digital mapping, both ambient renderers for every minute, interval boundaries and animation samples.

Inter letter outlines are included for the small Runway labels. To recreate them install Python with fontTools and run python3 type.py. This invokes fetch-fonts.py, which checks the included files against fonts.json and uses curl for missing files. No external fonts are required to view the HTML.

## Origin and credits

Pip takes the arched clock composition from the [Xiaomi Watch 6 hands-on review](https://finance.sina.cn/2026-12-10/detail-inkcsihe6311252.d.html?vt=4) and [Watch S5 41 mm companion dials](https://www.ithome.com/1/007/088.htm) as visual references. The original otter and pearl scene was created for this concept. Runway references the [narrow digital typography and vivid sports palette of Xiaomi Watch 5](https://4gnews.pt/xiaomi-watch-5-novo-smartwatch-wearos-vai-ter-preco-acima-dos-300-na-europa/). The perspective interval display is original. No stock watch assets, logos or reference photographs are included. No affiliation with Xiaomi.

Original artwork, custom clock numerals and code are under MIT. Shared player and export helpers were adapted from Verge and earlier studies. Inter is copyright 2020 The Inter Project Authors and distributed under the SIL Open Font License 1.1 in source/fonts/Inter-OFL.txt. The same terms cover extracted Inter outlines. External build dependencies are not bundled.


## Native port attribution

# Pip — original concept credits

Original source: Pip-Runway-Concepts.zip, created for the Wearhyst collection.
Pip takes the arched clock composition from the [Xiaomi Watch 6 hands-on
review](https://finance.sina.cn/2026-12-10/detail-inkcsihe6311252.d.html?vt=4)
and [Watch S5 41 mm companion dials](https://www.ithome.com/1/007/088.htm)
as visual references. The original otter and pearl scene was created for this
concept. No stock watch assets, logos or reference photographs are included.
No affiliation with Xiaomi.

Original artwork, custom numerals and original renderer were released under
MIT. The native port and authored resources are GPL-3.0-or-later. Historical
MIT and original README notices are preserved. Shared original player
resources include Inter outlines under SIL OFL-1.1; Pip does not use these
outlines in its native drawing. No font binaries are required for Pip.
