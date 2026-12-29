#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
c++ -std=c++17 -O3 terrain.cpp -o "$tmp"/relief
"$tmp"/relief > "$tmp"/dial.rgb
ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 2400x2400 -i "$tmp"/dial.rgb -frames:v 1 -threads 2 terrain.png
ffmpeg -loglevel error -y -i terrain.png -vf scale=1200:1200:flags=lanczos -quality 95 terrain.webp
