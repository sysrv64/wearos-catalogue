# Verge — original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive: Verge-Concept.zip. Our native port and original authored face resources are GPL-3.0-or-later. Historical MIT and OFL notices retained. The supplied concept README follows verbatim.

# Verge

A round hybrid watch face study. Open **Verge/Verge.html** in a browser. It works offline with no external requests. Choose Demo for a 15-second time lapse, Live for system time and date, or Always on for the ambient design. Drag upwards on the active face to scrub the current minute. The slider changes the time of day. With the dial focused, Space toggles playback and the arrow keys adjust time.

## How to read it

The blue hand points to hours. The white hand advances to the next minute as the two crests close in. The digital time uses the 24-hour clock. The small number counts seconds remaining, rounded up. The two spheres touch halfway through the minute and overlap as the interval closes. The small readouts can change position so the hands have a clear path.

The rim has sixty flutes. The arc between the two moving crests that contains the next minute mark loses one flute per second. In units of one minute mark, let m be the current minute and s the second. The centre is m + s / 60 and the two fronts are at centre ± (60 − s) / 2. They leave the opposite side together, travel 31 and 29 marks respectively in opposite directions, and meet at m + 1. A flash passes through the hub to launch the next pair.

The first second includes a brief handoff. The minute hand advances during the last 160 ms of the minute. Ambient mode uses hollow hands, dim markers, the digital time and minute-aligned updates. The seconds display, flare and moving light field are disabled.

## Files

- Verge/ contains the active, near-conjunction and ambient PNGs at 2400 × 2400 with transparent corners, a 1080 × 1080 H.264 video at 60 fps, the standalone HTML player and face.json.
- source/studio.cjs contains geometry, timekeeping and the procedural light field. It caches polar coordinates and the radial flute profiles, then updates a 6144-entry angular lighting table for each frame.
- source/export.cjs renders PNGs and video. source/preview.cjs embeds the renderer, vector outlines and licence notices in the HTML.
- source/test.cjs checks all 86,400 integer seconds, 1,440 readout layouts and ambient states, plus rollover and animation samples.

## Rebuild

Use Node.js 20 or newer. Run these commands inside source/.

    npm install
    npm run build
    npm run movies

Video export also requires FFmpeg with libx264. The player and normal build include font outlines. To rebuild those outlines, use Python with fontTools and run `python3 type.py`. The helper fetch-fonts.py checks the SHA-256 digests in fonts.json and downloads missing font files with curl. Preserve the OFL notice when distributing the outlines.

This is a design and animation reference. It does not include a Xiaomi installation package, an APK or Watch Face Format XML. On a watch, the lighting layer would need adaptation and power measurements.

## References and licences

The dark dial, fluted edge, two-tone batons and high digital readout reference the blue Xiaomi Watch 6 shown in [the launch coverage](https://www.ithome.com/1/040/118.htm) and [this hands-on review](https://finance.sina.cn/2026-12-10/detail-inkcsihe6311252.d.html?vt=4). [Xiaomi Watch 6 product page](https://www.mi.com/prod/xiaomi-watch-6). The countdown and the rendered artwork are independent work. No vendor files, photographs or logos are included.

Original code and rendering under MIT. Player and export helpers adapted from Poise and earlier studies under MIT. Inter is copyright 2020 The Inter Project Authors and distributed under SIL Open Font License 1.1 in source/fonts/Inter-OFL.txt. The same licence applies to the extracted glyph data. External build tools are not bundled.


## Native port attribution

# Verge — Original concept credits

Original concept archive: Verge-Concept.zip. Contemporary, independent artwork and mechanics; no vendor assets included.

The original concept's README credits:

The dark dial, fluted edge, two-tone batons and high digital readout reference the blue Xiaomi Watch 6 shown in [the launch coverage](https://www.ithome.com/1/040/118.htm) and [this hands-on review](https://finance.sina.cn/2026-12-10/detail-inkcsihe6311252.d.html?vt=4). [Xiaomi Watch 6 product page](https://www.mi.com/prod/xiaomi-watch-6). The countdown and the rendered artwork are independent work. No vendor files, photographs or logos are included.

Original code and rendering under MIT. Player and export helpers adapted from Poise and earlier studies under MIT. Inter is copyright 2020 The Inter Project Authors and distributed under SIL Open Font License 1.1 in source/concept/fonts/Inter-OFL.txt. The same licence applies to the extracted glyph data. External build tools are not bundled.

Native WFF port and original authored resources GPL-3.0-or-later; original MIT notice and OFL lettering retained.
