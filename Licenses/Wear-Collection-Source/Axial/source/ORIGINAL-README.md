# Axial

An independent interactive watch face concept for round OLED displays. Open **Axial/Axial.html** offline in a modern browser. All graphics and glyphs are embedded. The package contains a design prototype and renderer. There is no Wear OS installer.

## Reading the dial

Start at the central hour. Move right across the minute and second windows. The numbers stay upright while the two scales move clockwise. At 12:45:00 the minute zero is at the top and the second zero is at the right. At 12:47:38 the window gives the exact values even though neither is printed on a five-unit scale. The labels next to the reading axis fade away to leave room for those values.

In the last 1.35 seconds of each minute a dot moves from the outer rim to the divider. On an hour change it continues to the hour. The minute ring advances one division over 360 ms with smooth motion enabled. The exact figures switch together at the boundary. All positions derive from time, so no incremental angles accumulate. Always-on mode freezes the outer indices, hides seconds and the dot, and retains the same reading positions. No power budget or device certification is implied.

## Studio

* **Live** follows local device time. **Midnight** plays the last 3.5 seconds of December 30 and first 3 seconds of December 31, 2026. Tap the dial to pause, or use the time input to test another moment.
* Six presets change layout and colour together. Snow gives a monochrome outline. Mint shows all five fields. After selecting a preset you can adjust any parameter. The three colour channels have 40 swatches each.
* Choose a split, outline or taper window. Marks-only seconds retain a visible outer index even when other marks are hidden. Set smooth movement and the transfer dot independently.
* The first four fields occupy a separate track. The west field replaces the labels opposite the reading window. Steps use a 10,000-step target, stand hours a 12-hour target, and battery a 100% scale. The remaining empty tracks are optional. The calendar uses the preview date. All other fields are examples with no sensor or network connection.
* Choose the AOD layout and field visibility separately. Time only removes both scales. Turn off AOD fields for the sparsest view.
* Save PNG exports a 1200 px transparent-corner still. Export settings saves the dial configuration as JSON. Pass that object as the third argument to draw, adding time in seconds since local midnight and a JavaScript Date for the calendar.

## Files and rebuild

Axial/face.json contains the idea and option list. Axial.png is the overview, Axial-Styles.png shows six presets and Axial-Ambient.png shows all four ambient layouts. Individual active, outline, field and ambient dials are 2400 px. The silent 15-second film is 1080 × 1080 at 60 fps. It shows a minute change, a populated dial and midnight.

Use Node.js 22 or newer. The movie command also needs FFmpeg with libx264.

```sh
cd source
npm install
npm run build
npm run movie
```

The renderer in studio.cjs uses the same paths in the browser and Node. The board, preview and video scripts use the same options. Run npm test for the daily reading sweep, boundary checks, glyph coverage and ambient frame comparisons. Tests cover the prototype only.

To rebuild the embedded glyph paths, install Python 3 and fonttools, then run npm run font followed by npm run build. The font is bundled. The optional fetch-fonts.py helper uses curl to restore missing assets from the URLs and SHA-256 values listed in fonts.json.

## Credits

* The supplied open-source rotating-scale reference by Luka Kilic was studied for dial behaviour and customization. Its XML, assets and screenshots are excluded from this package. Axial uses original Canvas code, hand-drawn icons and shared utilities from the earlier studies credited in LICENSE. This is an independent project.
* Axial source and original artwork are released under MIT. See LICENSE.
* [Google Sans Flex](https://github.com/google/fonts/tree/main/ofl/googlesansflex) by The Google Sans Flex Authors is provided under SIL OFL 1.1. The typeface and extracted glyph data remain under that licence. See source/fonts/OFL.txt and source/fonts/TRADEMARKS.md.

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
