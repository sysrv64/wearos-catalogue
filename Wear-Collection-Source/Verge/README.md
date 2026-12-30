# Phaseclasp

Two opposing optical waves converge at the next minute mark in a round native Watch Face Format dial. A pearl minute hand, blue hour hand and digital readout remain functional. A source-derived 720-minute collision table selects four readout positions, and the prior position fades out before the new position fades in after a minute boundary. The original optical equations generate 66 textures from 420-pixel samples; the optical field is updated once per second after the quarter-second handoff interval. Crest beads, sphere positions, handoff flash and hands remain WFF-driven. This avoids persistent high-FPS procedural pixel computation on watch; exact hardware refresh is not promised.

The AOD uses the original hollow hands, faint tick marks and only minute-aligned time. The readout palette (not the authored blue optical field), date and countdown are native editable controls. The optional provider appears only when the countdown is hidden and its lower region is clear, never in AOD; providers are real Wear OS data.

## Reproduce

Run `npm ci --prefix source/concept` then `python3 generate-assets.py` with Node.js 20+ and `@napi-rs/canvas` 0.1.100 available. No bundled font binaries or render/video assets are needed: the original licensed Inter glyph outlines are supplied. `source/concept` retains original authoring equations and reference provenance. Asset regeneration checks immutable RGBA hashes and canonical XML. The reference PNGs are host proofs, not device screenshots.

Original authored watch face and resources: GPL-3.0-or-later. Original MIT concept and Inter OFL attribution retained in the collection's separate Licenses directory.

The internal face identifier and package remain stable for existing installations.
