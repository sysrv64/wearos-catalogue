# Overlap and Lustre

Two independent watch design studies. Open either HTML file in a modern browser. The players embed their renderer and glyphs, work offline and have no analytics or external dependencies. These studies are source material for a port. They do not install on a watch.

## Overlap

The main time is Almaty. The lower card compares two people's preferred hours on a 24-hour Almaty timeline. Blue is the home window and amber is the remote window. Mint is the intersection. The graph is a visual metaphor for availability. Its height has no probability or weather meaning. The white cursor points to the current minute. An amber tail can wrap past midnight to the left edge. The phone line shows either the remaining time together or the wait until the next window. The moving bezel follows seconds.

The example uses 08:00 inclusive through 20:00 exclusive in each city. The Tokyo preset on 29 December 2026 gives 08:00–16:00 Almaty time. At 10:09, 5 hours and 51 minutes remain. Presets include Tokyo, Dubai and London. The demo cycles through winter offsets. Live uses the browser time-zone database and the current difference between the two cities. It holds that offset constant across the chart, so a daylight-saving transition can affect the estimate. No calendars, contacts or location services are queried. For a calendar integration, intersect dated availability intervals as UTC instants before converting to display coordinates.

## Lustre

A procedural colour field follows twelve curved seams. A selected sector acquires five smaller folds. At the perimeter each fine boundary corresponds to a minute. During handover the outgoing and incoming sectors blend briefly. The reflected light follows the seconds hand. Switch between Bloom, Lagoon and Ember. In the animated preview, fifteen minutes of dial motion are compressed into the middle of the reel and the seconds hand recedes temporarily. Live follows the device clock.

## Controls and files

- Demo plays a 15-second study. Live follows the clock. Pause holds a pose. The slider sets time manually. The player starts paused if reduced motion is enabled.
- Tap the dial for AOD. Rect switches between circular and rounded rectangular screens.
- Each folder has face.json and an interactive player. The complete edition also includes four primary PNGs, two extra variations and a silent 1080 × 1080 H.264 film at 60 fps per design. Circular PNGs measure 2400 × 2400. Rectangular PNGs measure 1970 × 2400. All exported stills have transparent corners.
- The compact source edition omits PNGs and MP4s. Both editions have the same build scripts.

## Rebuild

Use Node.js 22 or later with npm. The movie exporter also needs FFmpeg with libx264. Run from this directory.

```sh
cd source
npm install
npm run build
npm run movies
```

For one film use `node export.cjs Lustre --video`. For stills use `node export.cjs Overlap`. Run `npm run html` to refresh both pages. The stored Inter outlines make a rebuild possible without a system font. To restore fonts or regenerate the outline cache from the source directory, install Python 3 and curl, then run the following.

```sh
python3 -m pip install fonttools
python3 fetch-fonts.py --force
python3 type.py
npm run build
```

The type builder fetches missing inputs automatically. The downloader uses Google Fonts URLs and compares SHA-256 checksums with fonts.json before replacing files. Review any upstream change to the font and its notice before updating a checksum.

## Porting notes

- source/studio.cjs is the shared drawing code. The draw function takes a Canvas 2D context, a square canvas width and a state object. Coordinates are in a 480-unit square. The rect variant uses a 394 × 480 inset and a separate bezel path.
- Pass face, time in seconds since midnight, ambient from 0 to 1, and rect. Overlap also accepts date, weekday, month, route and an optional offset in minutes. The example routes assume a common interval on the home date and support offsets from minus five hours to plus four. Lustre accepts palette 0, 1 or 2.
- Overlap uses custom stroked numeral paths and a clipped two-curve graphic. The edge scale uses arc length over the rounded rectangle. The mode-specific schedule lives in shared.
- Lustre stores the polar coordinate and edge mask per pixel and rebuilds colour ramps as light moves. Use a GPU fragment shader or pre-rendered layers for an embedded port. The browser renderer is a design reference. No hardware performance claims are made.
- Both ambient states quantize time before drawing. Minute-only updates suffice. Device-specific display limits and burn-in protection must be checked on the target hardware.

## Verification

Run `npm test`. The schedule was checked for every minute of the day against a separate minute-by-minute countdown for four UTC differences including London summer time. The tests also exercise alpha masks, minute-stable ambient frames, both screen shapes, and all 900 animation timeline states per face. Both players were opened in Chromium at a 390 × 844 CSS viewport and checked with the controls and 23:59:58. On a 240-pixel test render the mean RGB code level within the initial circular dial fell from 12.48% to 4.29% for Overlap and from 51.22% to 6.08% for Lustre. These are pixel statistics only. Neither design has been tested on physical hardware.

## Credits

Original code and artwork are distributed under MIT. Inter is copyright 2020 The Inter Project Authors and is distributed under SIL OFL 1.1. Keep source/fonts/Inter-OFL.txt with the original font and the extracted outlines. Both HTML files embed the licence texts. Overlap uses Inter at weights 590 and 700 for captions, with original paths for the large digits. Lustre uses no on-dial typography. No Apple software, fonts, artwork, screenshots or logos are bundled. This project is independent of Apple.

Build dependencies include [Canvas for Node](https://github.com/Brooooooklyn/canvas), [fontTools](https://github.com/fonttools/fonttools) and [FFmpeg](https://ffmpeg.org/). The font project is [Inter](https://github.com/rsms/inter). See REFERENCES.md for the visual research.
