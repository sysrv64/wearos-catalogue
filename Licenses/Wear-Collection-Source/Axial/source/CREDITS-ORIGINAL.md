# Axial attribution

- Production WFF implementation: kerneldroid (sysrv64), GPL-3.0-or-later.
- Original Axial concept and Canvas implementation: Axial contributors (MIT).
  The full original MIT notice and inherited author acknowledgments are retained.
- Rotating-scale visual idea: Google Pixel Watch Concentric. Concentric by Luka
  Kilic (https://github.com/lukakilic/concentric-watch-face) was reviewed for
  behavior and customization. This port incorporates the user's independently
  authored Axial design; no assets or XML from Luka Kilic's reference are copied.
- Font: Google Sans Flex, the Google Sans Flex Authors, SIL OFL 1.1. The exact
  supplied variable-axis instantiations are preserved by source; derivative
  native font subsets and glyph outlines are under OFL-1.1.
- Source dependency @napi-rs/canvas 0.1.100 (MIT), for deterministic authored
  static mask and preview generation. It is not linked or shipped in the APK.
