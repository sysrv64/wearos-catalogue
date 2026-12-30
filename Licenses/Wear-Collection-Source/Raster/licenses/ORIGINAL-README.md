# Capstan / Raster

Two independent display studies using external visual references. Each runs locally in a browser. These are design and motion references for a future port. No watch firmware, app or installable face is included.

Open **Capstan/Capstan.html** or **Raster/Raster.html** directly. Every drawing routine and glyph is embedded. Live reads the device clock in 24-hour time. Pause freezes the display. Drag the time slider to set a precise second. Tap the face for AOD. Demo plays an accelerated sequence with an ambient transition. Reduced motion starts paused.

## Reading the dials

**Capstan** turns a pair of imaginary hands into an elastic belt drive. The larger white wheel gives the hour, the smaller orange wheel the minute. The printed values stay upright. The calendar tensions the opposite side. A bright bead runs past 60 marks, starting on the outward edge of the minute wheel. At 06:00 the date fits between both wheels. Near 12:00 the hour wheel retracts. The demo first advances one minute and then winds through 59 minutes with the seconds bead hidden during fast winding.

**Raster** has two drawings of each numeral. A horizontal line sweeps from the top of the hour to the foot of the minute. Above it the type is solid. Below it the figures are lit on a nine-column matrix. At second 30 the line sits precisely between rows. At rollover the new minute begins in dots. The demo compresses a full scan into eleven seconds and then shows AOD.

Each folder holds the English face.json, active and ambient PNGs at 2400 square with transparent corners, a standalone editable HTML and a silent 1080-square H.264 reel lasting 15 seconds at 48 fps. The two players share the same editable master source.

## Build

Use Node.js 22 or newer with npm. FFmpeg with libx264 is only needed for movies. The bundled outlines allow all rendering to run without a system font installation.

```sh
cd source
npm install
npm run build
npm run movies
```

To export just one face, run `node export.cjs Raster` or `node export.cjs Capstan --video`. Use `npm run html` to bundle the two HTML files. The following optional commands refresh fonts and regenerate lettering from the same directory. They require Python 3, curl and fontTools.

```sh
python3 -m pip install fonttools
python3 fetch-fonts.py --force
python3 type.py
npm run build
```

The type builder calls fetch-fonts.py automatically when a font or notice is missing or damaged. fonts.json records the Google Fonts URL and SHA-256 for each upstream file. Downloads go to temporary storage first. A mismatched download stops the refresh. Check upstream releases and licence changes before updating any hashes. The original TTFs, notices and cached vector paths ship in the archive so a future upstream change cannot break an offline port.

## Porting

Use source/studio.cjs as the authoritative renderer. The coordinate space is 480 by 480. The draw function takes a 2D canvas context, a square pixel size and a state object. Supply face, seconds since local midnight including fractions, weekday in three uppercase English letters, day of month as date, and ambient in the range 0 to 1. The movie time function is separate. Use the live clock in a port.

- Capstan uses transmission for centres, belt for support lines and arc lengths, and capstan for the drawing order. Preserve the wheel order and clockwise path to keep the zero point stable. The outer ticks are stationary.
- Raster uses the type array of original SVG paths plus a matching bitmap table. Use even-odd fill. The figure 9 is an inverted 6. The dots are explicit shapes. Only the orange line clips the two layers.
- Both ambient drawings depend on whole minutes. A port can invalidate once per minute, skip seconds and honour platform burn-in protection. Validate brightness and battery use on target hardware.

## Verification

Run `npm test` from source. The test samples the belt and wheel clearance once per second across a whole day, checks minute-stable ambient frames and verifies the circular alpha mask. The smallest measured gap between visible wheels is 6 design units. In the included hero poses the mean normalized RGB value inside the display drops from 13.94% to 1.49% for Capstan and from 26.53% to 2.61% for Raster. These are drawing statistics only. The previews have been exercised in Chromium. No hardware measurements were made.

## Credits

The original dial code, heavy display figures and dot patterns are provided under the included MIT licence. See REFERENCES.md for the visual study. The original study states that no company logos, product screenshots, proprietary reference fonts or vendor watch artwork are included. Names of other products belong to their respective owners. This is an independent project.

- [Doto](https://github.com/oliverlalan/Doto) by the Doto Project Authors, 2024. SIL OFL 1.1. The caption uses ROND 100 and weight 850. See source/fonts/doto-OFL.txt.
- [Space Mono](https://github.com/googlefonts/spacemono) by the Space Mono Project Authors, 2016. SIL OFL 1.1. Regular is used for compact readouts. See source/fonts/spacemono-OFL.txt.
- The two OFL texts cover the corresponding extracted outlines in letters.json and the players. Preserve the notices when sharing those files.
- Build tools include [Canvas for Node](https://github.com/Brooooooklyn/canvas), [fontTools](https://github.com/fonttools/fonttools) and [FFmpeg](https://ffmpeg.org/). Tool binaries are not bundled.

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
