#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Fast, source-only regression gate; no device, private key, or generated assets.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tools=$(realpath "$1")
export PATH="$tools/node-v24.24.0-linux-x64/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
src="$repo/Wear-Collection-Source"
python "$src/tools/check-catalog.py"
python "$src/tools/test_preview_fixtures.py"
python "$src/Headroom/source/test-port.py"
python "$src/Waymark/source/test_route.py"
python "$src/tools/test_flavor_metadata.py"
python "$src/tools/test_motion_budget.py"
python "$src/tools/test_native_motion.py"
python "$src/Capstan/source/test_calendar_geometry.py"
python "$src/tools/motion_budget.py"
python "$src/tools/test_native_build_contract.py"
python "$repo/ci/check-attribution.py"
python "$src/tools/test_normalize_wff.py"
python "$src/tools/test-editor-schedules.py"
python "$src/tools/test-live-data.py"
python "$src/tools/test-palette-expansion.py" "$src"
python "$repo/publisher/test_optimizer.py"
python "$repo/publisher/test_styles.py"
python "$repo/publisher/test_color_bindings.py"
python "$repo/publisher/test_live_provider.py"
