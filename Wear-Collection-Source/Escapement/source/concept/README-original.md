# Escapement

A wandering-hour timepiece with a restrained, geometrical instrument dial. A perfectly circular sage hour carriage moves across the 00–60 minute semicircle. Its numeral stays upright, and a separate short radial pointer indicates the exact minute on the calibrated perimeter. At each hour boundary the carriage returns to 00 and advances to the next hour.

A single large, centered HH:MM readout is always present. It answers the essential question immediately without searching for two displaced numerals. The calibrated arc, small central pivot and thin lower seconds rack support the mechanism without competing with time. Date and seconds lie on the same axis.

The dial uses a neutral black base, cool-gray scale, warm ivory time and low-chroma sage carrier (#B4CEAD). There are no fluorescent shades, asymmetrical housing shapes, gradients, floating decorative cards or simulated sensor values. AOD uses the same arrangement with a thin outline circle, fixed time, sparse scale and no seconds. Steel and grayscale composition variants are supplied.

## Reproduce

Dependencies: C++17 compiler, Bash, Inkscape and Python 3 with Pillow for contact sheets.

```sh
./source/render.sh
./source/render.sh /tmp/escapement
c++ -std=c++17 -O2 -Wall -Wextra -Werror source/Escapement.cpp -o /tmp/escapement
/tmp/escapement --time 23:59:59 --date 31 --size 2400 > /tmp/dial.svg
inkscape /tmp/dial.svg --export-filename=/tmp/dial.png
```

Options: `--time HH:MM:SS`, `--date 1..31`, `--palette 0|1|2` (sage, steel, grayscale), `--size 128..8000`, `--aod`. The default fixture is 10:09:34 / 24. Values are genuine input parameters, not claims of runtime sensor or Wear OS integration.

Font outlines are bundled, including the actual colon glyph. See NOTICE and the SIL OFL license. Source licensed GPL-3.0-or-later. This is a design concept, not WFF or an APK.
