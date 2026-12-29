#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tools=$(realpath "$1")
out=$(realpath -m "$2")
[ ! -e "$out" ] || { echo "output exists" >&2; exit 2; }
mkdir -p "$out"
source="$out/authoring"
bash "$repo/ci/test-source.sh" "$tools"
bash "$repo/ci/generate-local.sh" "$tools" "$source"
[[ -z "${WEARHYST_WEBP_DIR:-}" || -n "${WEARHYST_TUCK_CLASSPATH:-}" ]] || { echo "WebP directory requires explicit Tuck classpath" >&2; exit 2; }
if [[ -n "${WEARHYST_TUCK_CLASSPATH:-}" ]]; then
  args=(--classpath "$WEARHYST_TUCK_CLASSPATH")
  if [[ -n "${WEARHYST_WEBP_DIR:-}" ]];then args+=(--codec webp --webp-dir "$WEARHYST_WEBP_DIR");fi
  python "$repo/publisher/optimize_generated.py" "$source" "$out/optimized" "${args[@]}"
  source="$out/optimized"
fi
# Ephemeral debug signing, never use or upload a production key.
key="$out/ci-debug.keystore"
trap 'rm -f "$key"' EXIT
keytool -genkeypair -keystore "$key" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 30 -dname "CN=Wear CI, O=Local build, C=US" -noprompt
python "$source/build.py" --out "$out/apks" --tools "$tools/android-16" --android "$tools/android-36/android.jar" --key "$key" --validator "$tools/downloads/wff-validator.jar" --memory "$tools/downloads/memory-footprint.jar"
python "$source/tools/verify-collection.py" --apk-dir "$out/apks" --tools "$tools/android-16" --validator "$tools/downloads/wff-validator.jar" --memory "$tools/downloads/memory-footprint.jar" --workers 2 --out "$out/verification"
rm -f "$key"
