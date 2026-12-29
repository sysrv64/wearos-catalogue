# Pli

Live serif digital time surrounded by the original sculpted paper folds; the rim represents remaining minutes until a real connected phone ETA or next event.

## Reading the face

Read the clock normally. When the phone supplies a deadline within the next hour, remaining minutes illuminate the creases and its ETA or event text appears. Without data the clock remains visible.

Dark dial, dim digits and sparse crease outlines when a real countdown is available.

The dedicated slot uses the Wearhyst watch companion when authorized and connected, otherwise it is empty. It does not fabricate a route, deadline, alarm or navigation direction. The user can hide the data or choose another compatible provider via the native editor. Optional metric slots remain available.

## Source and build

The original editable renderer and asset recipes are under `source/`. The committed `res/raw/watchface.xml` is the canonical live scene. Run `python3 generate-assets.py` to rebuild the artwork and neutral picker (without journey or deadline data). Historical scene generators refuse to overwrite the canonical live runtime scene; recreating a missing scene applies the live migration. See `../README.md` for common build dependencies and generated assets. Original concept notes remain for provenance, not as runtime behavior.

```sh
python3 build.py Pli
```

Official schema validation is separate from physical-device verification.

The generated picker is a fixed source-art snapshot of the neutral scene. Host-render comparison validates layout and data absence; actual device rendering is not certified.
