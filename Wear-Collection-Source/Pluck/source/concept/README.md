# Pluck

An independent analogue dial study inspired by the graphic restraint of Nothing and CMF. A flexible scale, a moving pick and a split hand replace a conventional seconds hand. All motion is silent. All artwork is drawn in code.

## Try it

Open **Pluck/Pluck.html** offline. Drag along the active rim to pluck the markers in either direction. The gesture is visual and leaves clock time untouched. Tap the centre or AOD to switch ambient mode.

- **Demo** plays the 15-second reel. After the real-time opening it retracts the pick while fast-forwarding to the next hand alignment. The pick returns at normal speed before AOD.
- **Live** follows the local clock. **Pause** holds a frame. Drag the time slider to set a different pose.
- **Slow** shows the release at one fifth speed. **Unison** moves the hands through a meeting and holds the exact alignment briefly.

Reduced motion starts the player paused. Use the player in a browser that supports Canvas and pointer events. The gesture belongs to the interactive study. A port will need to account for system gestures on the target watch.

## The design

The orange pick points to seconds. Each passing second loads and releases a flexible marker. Six repeating waves of long and short markers create a recognisable silhouette. Every fifth marker is wider and ivory. The short orange hour hand has two perforated halves. They separate symmetrically when the ivory minute hand approaches. Read the hour along their bisector. At exact alignment, both colours and both hand lengths remain visible.

The calendar prefers the bottom of the dial. It moves above the centre or into a side column when a hand approaches. Ambient mode keeps this behaviour and the opening fork. The pick, colour trail, finger response and motion of the scale stop. The clock samples the start of each minute and switches to thin outlines.

## Files

Pluck/ contains the standalone player, English face.json, three 2400 square PNGs with transparent corners, a 15-second H.264 reel and a 10-second close-up. Both movies are 1080 square at 60 fps. Active and AOD use 10:09 on Tuesday 29 December 2026. The extra still shows the exact alignment at 10:54:32.727… .

## Rebuild

Use Node.js 22 or later and npm. Install FFmpeg with libx264 for video. Run these commands from the project root.

```sh
cd source
npm install
npm run build
npm run movies
```

The build runs the tests, exports the stills and bundles the player. Use `node export.cjs Pluck --detail` for just the close-up. Files are written to the adjacent Pluck directory. All font outlines are cached. To restore the Doto inputs or rebuild lettering from the same source directory, use Python 3, curl and fontTools.

```sh
python3 -m pip install fonttools
python3 fetch-fonts.py --force
python3 type.py
npm run build
```

The type builder automatically fetches absent inputs. The downloader verifies the Google Fonts files against the hashes in fonts.json before replacing local copies. If upstream content changes, review its licence and bytes before changing the manifest.

## Porting

The master renderer is source/studio.cjs. Call draw with a Canvas 2D context, square pixel size, and a state containing local seconds since midnight, weekday as a three-letter uppercase English string, day number and ambient in [0,1]. The design grid is 480 square. Omit story and the detail camera for a live port.

- drive computes time relative to the nearest release modulo 60. The tip deflection follows the pick before a damped return. The frequencies are artistic motion parameters. There is no audio generation.
- spine integrates 16 equal-length segments. The root stays fixed and the contour length stays constant as the marker bends. Straight markers take a simpler rendering path.
- joint uses the shortest angular separation. Both halves pivot by up to 0.18 radians. The minute pointer always follows its ordinary clock angle.
- dateSlot evaluates four positions in priority order. The side layout stacks the weekday and date.
- preview.template.html supplies local pointer impulses via the touch map. Each entry contains age in seconds and dir of +1 or -1. The impulses decay even while clock time is paused.

## Checks

The included tests check the calendar against padded hand strips at every whole second in a 12-hour cycle, all eleven alignments, marker length during bending, repeatability, circular alpha and ambient stability. The HTML was exercised in Chromium at a 390 × 844 viewport including a drag and return to rest. The preview is a concept for porting. No physical watch or installable watch package was tested.

## Credits

Original hand geometry, marker animation and interaction are distributed under the included MIT licence. The player and drawing helpers build on the earlier Capstan, Raster and Hopper studies. No branded artwork or proprietary type files are included. This independent study is unaffiliated with Nothing.

The calendar uses [Doto](https://github.com/oliverlalan/Doto), copyright 2024 The Doto Project Authors, under SIL OFL 1.1. ROND is 100 and wght is 850. Keep source/fonts/doto-OFL.txt with the font and its extracted outlines. The standalone HTML includes both licence texts. External build tools include [Canvas for Node](https://github.com/Brooooooklyn/canvas), [fontTools](https://github.com/fonttools/fonttools) and [FFmpeg](https://ffmpeg.org/).
