# Turnpoint

The precision dial rotates with real local time. A compact readout displays navigator-reported progress or explicitly labeled time estimate, not route directions.

## Reading the face

The fixed index reads the rotating minute dial; the native digital clock and independent sensor gauges remain available. ROUTE is reported progress and TIME a time estimate, with ETA from the phone when available.

Reduced dial and native time, with a thin progress indicator only while fresh data is available.

The dedicated slot uses the Wearhyst watch companion when authorized and connected, otherwise it is empty. It does not fabricate a route, deadline, alarm or navigation direction. The user can hide the data or choose another compatible provider via the native editor. Optional metric slots remain available.

## Source and build

The original editable renderer and asset recipes are under `source/`. The committed `res/raw/watchface.xml` is the canonical live scene. Run `python3 generate-assets.py` to rebuild the artwork and neutral picker (without journey or deadline data). Historical scene generators refuse to overwrite the canonical live runtime scene; recreating a missing scene applies the live migration. See `../README.md` for common build dependencies and generated assets. Original concept notes remain for provenance, not as runtime behavior.

```sh
python3 build.py Turnpoint
```

Official schema validation is separate from physical-device verification.

The generated picker is a fixed source-art snapshot of the neutral scene. Host-render comparison validates layout and data absence; actual device rendering is not certified. Turnpoint’s picker contains an explicitly illustrative battery reading and an unavailable heart-rate reading.
