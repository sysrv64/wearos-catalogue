#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Generate raw resources, publish the source-bound index, link and sign WHC data.
# The signing key is owned by the developer and never copied into this repository.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
if [[ $# != 5 ]]; then
  echo "Usage: $0 <wear-tools> <new-build-dir> <catalogue-private-key.pem> <revision> <output.whc>" >&2
  exit 2
fi
tools=$(realpath "$1")
build=$(realpath -m "$2")
key=$(realpath "$3")
revision="$4"
output=$(realpath -m "$5")
[[ "$revision" =~ ^[1-9][0-9]*$ ]] && ((revision>=9)) || { echo "Revision must be >=9" >&2; exit 2; }
[[ ! -e "$output" && ! -e "$build" ]] || { echo "Choose new output and build paths." >&2; exit 2; }
[[ -f "$key" ]] || { echo "Missing owner catalogue key" >&2; exit 2; }
# Check the release trust root; support both an encrypted owner key and a CI-provided plain PEM.
passargs=(-passin pass:)
if [[ -n "${WEARHYST_CATALOGUE_PASSWORD:-}" ]]; then passargs=(-passin env:WEARHYST_CATALOGUE_PASSWORD); fi
openssl pkey -in "$key" "${passargs[@]}" -pubout -outform DER | cmp - "$repo/publisher/catalogue_key.der"
bash "$repo/ci/test-source.sh" "$tools"
mkdir -p "$build" "$(dirname "$output")"
bash "$repo/ci/generate-local.sh" "$tools" "$build/authoring"
tree="$build/authoring"
[[ -z "${WEARHYST_WEBP_DIR:-}" || -n "${WEARHYST_TUCK_CLASSPATH:-}" ]] || { echo "WebP directory requires explicit Tuck classpath" >&2; exit 2; }
if [[ -n "${WEARHYST_TUCK_CLASSPATH:-}" ]];then
  args=(--classpath "$WEARHYST_TUCK_CLASSPATH")
  if [[ -n "${WEARHYST_WEBP_DIR:-}" ]];then args+=(--codec webp --webp-dir "$WEARHYST_WEBP_DIR");fi
  python3 "$repo/publisher/optimize_generated.py" "$tree" "$build/optimized" "${args[@]}"
  tree="$build/optimized"
  # Validate actual optimized resources before signing a new catalogue.
  key_debug="$build/optimizer-test.p12"
  trap 'rm -f "$key_debug"' EXIT
  keytool -genkeypair -storetype PKCS12 -keystore "$key_debug" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -validity 2 -dname "CN=Optimizer QA" -noprompt
  python3 "$tree/build.py" --out "$build/optimized-apks" --tools "$tools/android-16" --android "$tools/android-36/android.jar" --key "$key_debug" --validator "$tools/downloads/wff-validator.jar" --memory "$tools/downloads/memory-footprint.jar"
  python3 "$tree/tools/verify-collection.py" --apk-dir "$build/optimized-apks" --tools "$tools/android-16" --validator "$tools/downloads/wff-validator.jar" --memory "$tools/downloads/memory-footprint.jar" --workers 2 --out "$build/optimized-verification"
  rm -f "$key_debug"
fi
python3 "$repo/publisher/publish_catalogue.py" "$tree" "$build/published" --compatibility "$repo/publisher/compatibility.json"
tmp=$(mktemp -p "$(dirname "$output")" .wearhyst-XXXXXX.whc)
trap 'rm -f "$tmp"' EXIT
python3 "$repo/publisher/wearhyst.py" "$tree" "$build/published" "$tools/android-16/aapt2" "$tools/android-36/android.jar" "$key" "$tmp" "$revision"
mv -n "$tmp" "$output"
[[ -s "$output" && ! -e "$tmp" ]] || { echo "Output publication failed" >&2; exit 1; }
echo "Created signed runtime catalogue: $output"
