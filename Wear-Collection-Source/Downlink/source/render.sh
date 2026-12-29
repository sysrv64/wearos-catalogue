#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
g++ -std=c++17 -O3 -march=native phosphor.cpp -o build/phosphor
bash still.sh 2400 0 68 build/Downlink-Active
bash still.sh 2400 1 68 build/Downlink-AOD
if [[ "${1:-}" != --video ]]; then exit 0; fi
mkdir -p build/frames
one(){
 local index=$1
 local lo=$((index*90))
 local hi=$((lo+90))
 if [[ "$index" == 3 ]]; then hi=361; fi
 node run.js 2160 0 "$lo" "$hi" 30 | ./build/phosphor 1080 540 0 1 2 | ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1080x1080 -framerate 30 -i - -threads 2 -c:v png -compression_level 2 -start_number "$lo" build/frames/%03d.png
}
pids=()
for ((i=0;i<4;i++));do one "$i" & pids+=("$!"); done
for pid in "${pids[@]}"; do wait "$pid"; done
node run.js 2160 1 360 361 30 | ./build/phosphor 1080 540 1 1 2 | ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1080x1080 -i - -frames:v 1 build/frames/night.png
test -f build/frames/360.png
ffmpeg -v error -y -framerate 30 -i build/frames/%03d.png -loop 1 -framerate 30 -i build/frames/night.png -filter_complex "[0:v]format=gbrp,tpad=stop_mode=clone:stop_duration=3[active];[1:v]format=gbrp[ambient];[active][ambient]blend=all_expr='A*(1-clip((T-12)*2,0,1))+B*clip((T-12)*2,0,1)':shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -threads 5 -an -t 14.5 -c:v libx264 -crf 14 -preset fast -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart build/Downlink.mp4
