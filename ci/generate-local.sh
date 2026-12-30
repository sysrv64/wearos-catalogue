#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tools=$(realpath "$1")
out=$(realpath -m "$2")
[ ! -e "$out" ] || { echo "output exists" >&2; exit 2; }
mkdir -p "$out"
export PATH="$tools/node-v24.24.0-linux-x64/bin:$PATH"
export TZ=UTC LANG=C.UTF-8 LC_ALL=C.UTF-8
export npm_config_cache="$out/.cache/npm-cache"
export XDG_CACHE_HOME="$out/.cache/xdg-cache" XDG_CONFIG_HOME="$out/.cache/xdg-config"
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME"
export PYTHONDONTWRITEBYTECODE=1
source="$out"
cp -a "$repo/Wear-Collection-Source/." "$source/"
python "$repo/ci/restore-licenses.py" "$source" --clean-required
python "$repo/ci/fetch-fonts.py" "$source" --cache "$out/.cache/font-cache" --clean-required
export OVERLAP_INTER="$source/fonts/Inter.ttf"
for d in "$source" "$source/Downlink" "$source/Pli" "$source/Passage/source" "$source/Crosslight/source/concept" "$source/Skyfold/source/concept" "$source/Detent/source/concept" "$source/Capstan/source/concept" "$source/Hopper/source/concept" "$source/Pluck/source/concept" "$source/Overlap/source/concept" "$source/HighPass/source/concept" "$source/Ink/source/concept" "$source/Poise/source/concept" "$source/Verge/source/concept" "$source/Inlay/source/concept" "$source/Floret-Bloom/source/concept" "$source/Axial/source/concept" "$source/Headroom/source" "$source/Waymark/source/concept"; do
  npm ci --prefix "$d" --no-audit --no-fund
done
node "$source/Floret-Bloom/source/concept/motion-reference-test.cjs"
node "$source/Poise/source/concept/motion-reference-test.cjs"
python "$repo/ci/generate.py" "$source" --clean-required --jobs 3
python "$source/tools/check-catalog.py" --require-generated
