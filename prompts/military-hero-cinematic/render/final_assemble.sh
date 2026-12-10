#!/usr/bin/env bash
# Build the 90 s film from Kaggle outputs: CLIPS dir with v01.mp4..v24.mp4, AUDIO dir with score.wav and line_0.wav.
# Usage: bash final_assemble.sh <clips_dir> <audio_dir> <out.mp4>
set -euo pipefail
CLIPS=$1; AUDIO=$2; OUT=$3; B=$(mktemp -d)
USE=(5 3 4 3 4 4 4 3 4 4 4 4 3 4 4 3 4 4 3 4 4 4 4 3)
: > "$B/list.txt"
for i in $(seq 1 24); do
  n=$(printf %02d "$i"); d=${USE[$((i-1))]}
  len=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$CLIPS/v$n.mp4")
  # stretch clips shorter than their slot (LTX gives ~4.04 s), else trim
  f=$(python3 -c "print(max(1.0, $d/$len))")
  ffmpeg -y -v error -i "$CLIPS/v$n.mp4" -an -t "$d" -vf "setpts=$f*PTS,fps=24,scale=1920:1108:flags=lanczos,crop=1920:1080,unsharp=5:5:0.4,eq=contrast=1.04:saturation=1.05,setsar=1" \
    -t "$d" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p "$B/$n.mp4"
  echo "file '$B/$n.mp4'" >> "$B/list.txt"
done
ffmpeg -y -v error -f concat -safe 0 -i "$B/list.txt" -vf "fade=t=in:st=0:d=1,fade=t=out:st=88.5:d=1.5" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p "$B/video.mp4"
# Score: 90 s, ducked under the line (1:24.0), fade out. Line: pitched ~10 % deeper, light room reverb.
ffmpeg -y -v error -i "$AUDIO/score.wav" -i "$AUDIO/line_0.wav" -filter_complex \
 "[0:a]atrim=0:90,aresample=48000,volume='if(between(t,83.6,86.6),0.2,0.8)':eval=frame,afade=t=in:d=1,afade=t=out:st=86.5:d=3.5[m];\
  [1:a]aresample=48000,asetrate=48000*0.9,aresample=48000,highpass=f=70,aecho=0.8:0.5:40:0.18,loudnorm=I=-16:TP=-2,volume=1.4,adelay=84000|84000,apad=whole_dur=90[v];\
  [m][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95,pan=stereo|c0=c0|c1=c0[a]" \
 -map "[a]" -c:a pcm_s16le "$B/mix.wav"
ffmpeg -y -v error -i "$B/video.mp4" -i "$B/mix.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
echo "wrote $OUT"
