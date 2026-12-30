# Waymark R2

Waymark is an interactive design prototype for round watches. It combines the next appointment with a walking estimate to answer one question at a glance. **When should I leave?**

![Waymark with the departure time, a different route scale, daily activity and always-on mode](Waymark/Waymark.png)

[Open the offline preview](Waymark/Waymark.html) · [Motion study](Waymark/Waymark.mp4) · [Palettes](Waymark/Waymark-Palettes.png) · [Always-on layouts](Waymark/Waymark-Ambient.png)

Download the HTML file and open it in a modern browser. No server, account or API key is required. The Live button uses local date and time. Activity, battery levels, navigation, weather and meetings are sample inputs. The project contains a renderer and design assets. It does not install on a watch.

## The departure line

![The badge reads LEAVE 10:24, GO NOW and ETA 10:45 in three examples](Waymark/Waymark-Timing.png)

For a 10:40 appointment and a 16-minute walk, departure is due at 10:24. At 10:09 the badge gives that time and the margin is +15m. At 10:24 the badge reads GO NOW. At 10:29 it shows the projected arrival of 10:45 with a margin of −5m.

The stop on the lower line splits the remaining interval into walking time on the left and spare time on the right. When the walk consumes the entire interval the stop stays at the end. The signed number still reports the deficit. This is a minute-resolution illustration with no allowance for travel uncertainty.

## Dial layout

- The two outer tick scales correspond to steps and energy. The sample daily goals are 10,000 steps and 2,400 kcal.
- The horizontal strip gives watch battery percentage, pulse and phone battery percentage. The pulse mark is decorative.
- The six-sided tile shows distance and relative bearing. Always-on mode substitutes a stationary location pin.
- The lower row carries the meeting time and destination. After the event minute passes, the Daily layout shows activity, floors, distance and sunset. Its scale measures progress towards 60 active minutes.

The preview supports six palettes, three line styles, three ambient views, time editing, data controls and PNG or JSON export. Tap the dial to pause. The short destination field supports Latin text. Exported JSON can be passed to the renderer as state.

## Reproduce the artwork

Use Node.js 22 or later. The optional film export requires FFmpeg with libx264.

```sh
cd source
npm ci
npm run build
npm run movie
```

The build runs tests, regenerates the 2400 px individual dials and comparison sheets, and assembles the single-file HTML. The silent film is 15 seconds long at 1080 × 1080 and 60 fps.

The font outlines are precomputed. Only to rebuild them, install Python 3 with fonttools 4.61.1 and run npm run font before npm run build. The helper fetch-fonts.py uses curl and the digests in fonts.json to restore absent font inputs.

## Porting

[face.json](Waymark/face.json) describes the design and options. [studio.cjs](source/studio.cjs) is shared between the browser and the Node exports. All layout coordinates are relative to the centre of a 480-unit square.

Call draw(context, diameter, state). The time value is seconds from local midnight. The event value is the minute of the appointment relative to the same midnight. Use 1455 for 00:15 the following day. Supply walk in minutes, km in kilometres and bearing in clockwise degrees relative to the current heading. Set daily to true when navigation data is stale or the route cannot be estimated. Use event set to null when the calendar is clear.

Tests cover time arithmetic, badge changes, edge values, calendar boundaries and ambient stability. Real device data, hardware performance and battery usage still require verification during a port.

## Credits and licensing

Original source and artwork are available under the [MIT licence](LICENSE), including shared drawing utilities credited there. R2 builds on the earlier Waymark design. The artwork is drawn from code. No third-party watch face screenshots or commercial watch face resources are distributed here.

[Google Sans Flex](https://github.com/google/fonts/tree/main/ofl/googlesansflex) by The Google Sans Flex Authors and its extracted outline data are provided under the [SIL Open Font License 1.1](source/fonts/OFL.txt). Retain the [font trademark notice](source/fonts/TRADEMARKS.md). The HTML embeds the notices. The renderer depends on [@napi-rs/canvas](https://github.com/Brooooooklyn/canvas) under MIT. Native dependencies are installed separately.
