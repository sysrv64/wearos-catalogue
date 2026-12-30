# Ink — original concept credits

Original project and native face author: **kerneldroid (sysrv64)**. Contributors and upstream acknowledgements below remain intact.

Original concept archive: Ink-Concept.zip. Our native port and original authored face resources are GPL-3.0-or-later. Historical MIT and OFL notices retained. The supplied concept README follows verbatim.

# Ink

Open **Ink/Ink.html** locally. The demo compresses two minutes into 15 seconds. Choose Live for local time. Pause and drag the slider for a specific instant. Play resumes at normal speed. Hold the face or focus it and hold Space to reveal minute marks. Always on switches to the ambient study.

## The idea

The red hand tells hours and the longer white hand tells minutes. Watch the smaller red mark. It spends fifteen seconds on each of the four numerals, starting at twelve. It writes white ink into their strokes in even minutes and lifts it away in odd minutes. This makes the changing balance of solid and outlined type a record of elapsed time. At the minute change the final state is already the starting state for the next pass.

The nib follows the measured length of a custom vector path. The 1 and 2 share the first fifteen seconds in proportion to their lengths. At a pen lift it jumps straight to the next stroke. The numerals sit behind the hands, so the nib can briefly disappear under a hand. The red hour hand stays on top when the two hands overlap. The always-on study renders one frame per minute with empty contours and both hands.

## Working files

- Ink/ contains both 2400 × 2400 transparent-corner PNGs, an offline player, a 1080 × 1080 silent MP4 at 60 fps and face.json.
- source/studio.cjs is the single 480-unit drawing model used in the player and the exports. The custom numerals use straight segments and cubic Bézier curves. There are no font downloads.
- source/preview.cjs inlines the renderer and licence in an offline page.
- source/test.cjs samples the complete writing cycle at 60 Hz. It also checks each quarter boundary of a full day, the change in filled area, midnight, the hidden minute scale and ambient frame stability.

Use Node.js 20 or newer and npm. Run in source/.

    npm install
    npm run build
    npm run movies

The movie step also requires FFmpeg with libx264. The original drawing code and exports use the MIT licence. Shared export and player utilities are adapted from High Pass, Overlap and Lustre. The external build tools are not bundled.

The original visual study considered large outlined quarter numerals and contrasting hands in external watch-display references. The custom glyphs and two-minute ink cycle are independent work. No vendor artwork, logos or proprietary fonts are used. This is a design prototype for a round display. No device package or on-watch battery measurements are included.


## Native port attribution

# Ink — original concept credits

Original concept archive: Ink-Concept.zip. The original MIT study and its notice are retained. This native port and the collection's authored resources are GPL-3.0-or-later. No proprietary font or vendor artwork is included.

## Original credits

Ink contributors. Shared player and export scaffolding from High Pass, Overlap and Lustre. Independent study using external visual references. No fonts, brand assets or third-party artwork embedded.

The original visual study considered large outlined quarter numerals and contrasting hands in external watch-display references. The custom glyphs and two-minute ink cycle are independent work. No vendor artwork, logos or proprietary fonts are used. External build tools include [Canvas for Node](https://github.com/Brooooooklyn/canvas).

Editorial note: optional commercial product names and design-study links were removed from the published excerpt. Actual authorship, code and artwork provenance, copyright and applicable licence notices are retained.
