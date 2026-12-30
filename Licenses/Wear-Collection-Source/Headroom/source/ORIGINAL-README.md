# Headroom R2

A digital watch design for keeping track of the next hour. The clock, weekday and battery share a continuous upper panel. Tap the dial to expand the centre tile into an appointment while the current time stays in place.

![Day, night, meeting and always-on layouts](Headroom/Headroom.png)

[Interactive preview](Headroom/Headroom.html) · [Motion study](Headroom/Headroom.mp4) · [Six palettes](Headroom/Headroom-Palettes.png)

Download the HTML and open it locally in a modern browser. It works offline. **Live** uses local time and date. All calendar events, health readings, battery levels and weather are sample data. This is a code-rendered design concept. A device port and hardware testing are outside this package.

## Reading the countdown

![Time to the next appointment, the start of a meeting and its final seconds](Headroom/Headroom-Countdown.png)

At 10:08 the appointment at 10:30 is 22 minutes away. Each of the four lower segments covers 15 minutes. During the last 59 seconds the badge gives the exact seconds left. At the start of the appointment the label changes to Ends and the timer counts down to the end. The badge returns to seconds just before the meeting finishes. For longer waits the arc disappears and the badge uses hours and minutes.

Always-on mode uses black backgrounds, contour lines and minute precision. The countdown stays in place with no per-second changes. A battery reading of 10% or lower has a contrasting colour. A dash represents unavailable data.

## Preview controls

* **Last 10 seconds** replays the final ten seconds before the 10:30 meeting and pauses just after it begins.
* **Demo** shows the expanding tile and countdown in a 15-second sequence. Tap the active dial or press Space or Enter while it has focus to toggle the appointment.
* Choose a palette and try Day, Meeting, Night or No data. Drag the time slider to change minutes. **Save PNG** exports the current dial.
* The packaged individual dials are 2400 × 2400 PNGs with transparent corners. The silent motion study is 1080 × 1080 at 60 fps.

## Build

Use Node.js 22 or newer. The optional movie command needs FFmpeg with libx264.

```sh
cd source
npm ci
npm run build
npm run movie
```

The build runs the tests, regenerates the stills and creates the standalone HTML. Tests cover the full 24-hour cycle, calendar transitions, midnight, missing readings and ambient stability. To rebuild the supplied outline data, install Python 3 and fonttools 4.61.1 and run npm run font before the build. The helper fetch-fonts.py uses curl and known digests in fonts.json to restore missing font inputs.

## Source and porting notes

[face.json](Headroom/face.json) contains catalogue metadata. [studio.cjs](source/studio.cjs) is shared by the HTML, PNG and video exporters. It uses a 480-unit square with centre at (240, 240). The renderer accepts seconds since local midnight. The agenda uses sorted, non-overlapping events expressed as start minute, end minute, title and place. Minute 1445 represents 00:05 the following day. The embedded glyph subset covers the English samples. Extend source/type.py before adding other scripts.

## Credits

Original code and artwork are provided under the [MIT licence](LICENSE), including shared utilities credited there. R2 builds on Headroom. All panels and icons are drawn in code. No third-party watch face screenshots or commercial watch face resources are bundled.

[Google Sans Flex](https://github.com/google/fonts/tree/main/ofl/googlesansflex) by The Google Sans Flex Authors and the extracted outlines are provided under the [SIL Open Font License 1.1](source/fonts/OFL.txt). Retain the [trademark notice](source/fonts/TRADEMARKS.md). The HTML embeds the notices. The Node renderer uses [@napi-rs/canvas](https://github.com/Brooooooklyn/canvas) under MIT. Its dependencies are installed separately.
