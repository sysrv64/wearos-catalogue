#!/usr/bin/env bash
set -eo pipefail
n=$1
night=$2
start=$3
base=$4
style=${5:-vt}
zoom=${6:-2}
node run.js $((n*zoom)) $night $start $((start+1)) 30 $style | ./build/phosphor $n 480 $night 0 $zoom | ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s ${n}x${n} -i - -frames:v 1 "$base.png"
