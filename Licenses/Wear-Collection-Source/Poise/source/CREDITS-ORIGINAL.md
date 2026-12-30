# Poise — original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive: Poise-Concept.zip. Our native port and original authored face resources are GPL-3.0-or-later. Historical MIT and OFL notices retained. The supplied concept README follows verbatim.

# Poise

A 24-hour digital watch study for a round screen. Open **Poise/Poise.html** in a browser. It runs locally and contains the vector data and licence notices.

## Controls

- **Demo** plays an accelerated minute and returns to real speed for the change from 10:48 to 10:49.
- **Live** reads local browser time. **Pause** freezes it, then **Play** resumes at normal speed.
- Drag vertically on the active dial to explore one minute. The horizontal slider selects a time of day. Keyboard users can focus the face and use the up and down arrows or Space.
- **Always on** freezes the two rows at the balanced height, disables seconds and uses empty contours. The underlying clock keeps running.

## Reading the face

The hours sit above the minutes. A 1 in the hour row is red. A small red number on the moving divider gives seconds. The larger pair carries fine offset outlines. At 30 seconds both pairs are equally tall and the outlines disappear. During the first 550 ms of the next minute the new numbers settle back into their starting proportions.

## Design model

The drawing uses a 480-unit square. The total **filled vector area of the four large numerals** is held constant for each hour and minute combination. The target is recalculated when the time changes to the next minute. It excludes the thin outline accents, the divider and the seconds. Anti-aliasing and perceived brightness are independent of this constraint.

1. The font extraction script normalizes the outlines of Inter at 16 weights. It removes overlapping bars from the 4 before measuring or drawing outlines.
2. Each glyph is a set of quadratic curves. As the control points interpolate, the enclosed area is quadratic in the interpolation fraction. The areas of the two masters and their midpoint determine this polynomial.
3. Each row has a starting allocation based on its two numerals. The available transfer is limited by the lower capacity of the two rows. The hours lose the same amount that the minutes gain.
4. The renderer solves for the two weights after computing the new letter heights and widths. Equal heights do not require equal font weights.
5. The ambient model uses the same glyph geometry at the middle of the minute, with a dim outline and a black field.

The JavaScript renderer is a design reference. A watch port could sample the curve into assets or use a runtime vector renderer. An actual device build, power measurements and burn-in protection are outside this prototype.

## Build

From the source folder with Node.js 20+ and npm installed, run the following commands.

    npm install
    npm run build
    npm run movies

The build runs tests, creates four 2400 × 2400 PNGs and bundles the HTML player. For the silent 1080 × 1080, 60 fps film, install FFmpeg with libx264 first. The PNGs keep transparency outside the circular mask. The video uses a dark matte. The build requires no external fonts.

To regenerate the embedded data with Python and fontTools 4.61.1, run `python3 outlines.py` before the build. The included fetch-fonts.py checks SHA-256 digests in fonts.json and uses curl to recover missing or changed files. The outlines and the checked font are included.

The tests sample each second of a day plus additional points during the return. They check area conservation, containment, the equal heights at 30 seconds and all 1,440 ambient minute states.

## Credits

An external digital-display reference informed the asymmetric typography and fine contour echoes. The original study states that no reference branding, stock graphics or proprietary font files were used.

Original layout and code under MIT. The offline shell and export tools build on Ink and earlier studies under MIT. Inter is copyright 2020 The Inter Project Authors and licensed under SIL OFL 1.1. The font and derived outline data are covered by source/fonts/Inter-OFL.txt. Third-party build tools are not bundled.


## Native port attribution

# Poise original concept credits

Original supplied concept archive: Poise-Concept.zip. The original independent
layout and renderer, adapted offline player/exporter and derived Inter master
outlines are retained with historical MIT and SIL OFL 1.1 notices.

An external digital-display reference informed the asymmetric typography and fine
contour echoes. The original study states that no reference branding, stock
graphics or proprietary font files were used.

Original layout and code under MIT. The offline shell and export tools build on
Ink and earlier studies under MIT. Inter is copyright 2020 The Inter Project
Authors and licensed under SIL OFL 1.1. The font and derived outline data are
covered by the retained Inter-OFL.txt. Third-party build tools are not bundled.

Production Wearhyst native additions: GPL-3.0-or-later.
Poise Drawn is an explicitly renamed derived font, SIL OFL 1.1.

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
