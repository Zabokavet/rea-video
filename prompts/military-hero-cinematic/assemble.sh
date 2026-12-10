#!/usr/bin/env bash
# Stitch clips/01.mp4..24.mp4 into a 90 s 1080p/24fps film, trimming each to its planned length.
set -euo pipefail
cd "$(dirname "$0")"
USE=(5 3 4 3 4 4 4 3 4 4 4 4 3 4 4 3 4 4 3 4 4 4 4 3)   # seconds per shot, sums to 90
mkdir -p build; : > build/list.txt
for i in $(seq 1 24); do
  n=$(printf %02d "$i"); src="clips/$n.mp4"; d=${USE[$((i-1))]}
  [ -f "$src" ] || { echo "missing $src"; exit 1; }
  if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$src" | grep -q .; then
    extra=(); amap=0:a:0
  else extra=(-f lavfi -t "$d" -i anullsrc=r=48000:cl=stereo); amap=1:a; fi   # silent track if the clip has none
  ffmpeg -y -v error -i "$src" "${extra[@]}" -map 0:v:0 -map "$amap" -t "$d" \
    -vf "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=24,setsar=1" \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 -shortest "build/$n.mp4"
  echo "file '$n.mp4'" >> build/list.txt
done
ffmpeg -y -v error -f concat -safe 0 -i build/list.txt -c copy build/cut.mp4
if [ -f score.wav ]; then
  ffmpeg -y -v error -i build/cut.mp4 -i score.wav -filter_complex \
    "[0:a]volume=0.6[a0];[1:a]atrim=0:90,afade=t=out:st=88:d=2[a1];[a0][a1]amix=inputs=2:duration=first:normalize=0[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 256k military_hero_90s.mp4
else
  cp build/cut.mp4 military_hero_90s.mp4
fi
echo "wrote $(pwd)/military_hero_90s.mp4"
