# Inlay original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive Inlay-Concept.zip. Native authored work GPL-3.0-or-later; original MIT and font OFL attribution retained.

# Inlay

A round, digital watch face study. Open Inlay/Inlay.html directly in a modern browser. The player works offline. Tap the dial to advance one minute or drag the time slider. Try 10:09, 10:10 and 10:11 in sequence. The date moves from the left minute digit to the right, then up to the hour. At 11:11 the four digits part and hold the calendar between them.

## Gallery

- Inlay.png shows three palettes plus the matching ambient state of the first dial.
- Inlay-Active.png and Inlay-AOD.png show 10:09. Inlay-Center.png shows 11:11. Inlay-Six.png shows 11:16. Each is 2400 px square with transparent corners.
- Inlay.mp4 is a 15-second, 1080-square, 60 fps motion study. The demo skips selected minutes. The film ends with an ambient transition. The interactive player lets you select Always on independently.
- face.json describes the concept. The calendar example uses Tuesday 29 December 2026. Live follows the browser's local clock.

## Design

One shape has two scales. A zero has room for the weekday and date. The smaller counters of 6, 9 and 8 carry only the date. Open digits leave a shared central space for both. Priority goes to the rightmost zero, then the last 6 or 9, then the last 8. The day stays upright while its ten-lobed surround turns. The ambient version keeps each position fixed for the minute and hollows out the ink.

The layout uses a 480-unit square and the same vector paths for every output. The paths are aligned by arc length for the transition. The only live inputs are time and local date. For a watch implementation, the layout can be expressed as a finite selection of glyph placements. The motion here is a browser prototype. A port may substitute a short precomputed sequence or a direct state change. No Wear OS package, hardware test or battery certification is included.

## Rebuild

In source/ with Node 22 or later, run npm install, then npm run build. Run npm run movie with FFmpeg and libx264 on PATH. The renderer is in studio.cjs. The test covers 1,440 layouts, transition sampling and selected ambient invariance checks.

The font and reduced vector table are bundled. To regenerate the outlines with Python 3 and fonttools (tested with 4.61.1), run npm run font, then npm run build. The fetch-fonts.py helper verifies local files and uses curl for missing files listed in fonts.json. A changed upstream checksum requires manual review.

## Credits

Independent expressive design using external visual references. No endorsement or affiliation. Google Sans Flex, copyright 2015 The Google Sans Flex Authors, is distributed under SIL OFL 1.1. See source/fonts/OFL.txt and TRADEMARKS.md. The same font terms apply to letters.json and its embedded copy. The original typeface is available at https://github.com/google/fonts/tree/main/ofl/googlesansflex.

Code and original artwork are MIT licensed. See LICENSE for contributor notices, including the earlier player and rendering utilities. The source requires @napi-rs/canvas (MIT) for Node rendering. Third-party executable tools are not bundled.

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
