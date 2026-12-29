#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
export OMP_NUM_THREADS=4
g++ -std=c++17 -O3 -march=native -fopenmp paper.cpp -o build/render
node pli.js 2400 night 8 build/Pli-AOD.png
node pli.js 2880 5 | ./build/render 2880 0 181 30 | ffmpeg -v error -y -f rawvideo -s 2880x2880 -pix_fmt rgba -i - -vf 'scale=2400x2400:flags=lanczos' -frames:v 1 build/Pli-Active.png
if [[ "${1:-}" != --video ]]; then exit 0; fi
node pli.js 1080 night 9 build/low.png
node pli.js 1440 movie | ./build/render 1440 0 181 30 | ffmpeg -y -v error -f rawvideo -pixel_format rgba -video_size 1440x1440 -framerate 30 -i - -loop 1 -framerate 30 -i build/low.png -filter_complex "[0:v]format=gbrp,scale=1080:1080:flags=lanczos,tpad=stop_mode=clone:stop_duration=2.5,settb=1/30[day];[1:v]format=gbrp,settb=1/30[dark];[day][dark]xfade=transition=fade:duration=0.5:offset=7.4,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -t 9.6 -an -threads 5 -c:v libx264 -preset fast -crf 14 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart build/base.mp4
node pli.js 1440 7 | OMP_NUM_THREADS=4 ./build/render 1440 0 181 30 | ffmpeg -y -v error -f rawvideo -pixel_format rgba -video_size 1440x1440 -i - -vf scale=1080:1080:flags=lanczos -frames:v 1 build/end.png
ffmpeg -v error -y -i build/base.mp4 -loop 1 -framerate 30 -i build/end.png -loop 1 -framerate 30 -i build/low.png -filter_complex "[0:v]trim=end_frame=220,setpts=PTS-STARTPTS,format=gbrp,settb=1/30[v];[1:v]trim=end_frame=80,format=gbrp,settb=1/30[a];[2:v]trim=end_frame=80,format=gbrp,settb=1/30[b];[a][b]xfade=transition=custom:duration=0.666667:offset=0.1:expr='if(lte(hypot(X-W/2,Y-H/2),W/2*P*P*(3-2*P)),A,B)'[end];[v][end]concat=n=2:v=1:a=0,fps=30,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -t 9.6 -threads 5 -c:v libx264 -preset fast -crf 13 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart build/Pli.mp4
