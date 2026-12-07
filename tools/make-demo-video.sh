#!/usr/bin/env bash
# 从放映页 docs/demo-slides.html 逐页截图，合成演示视频（图文版）。
#
# 产物：docs/demo/wish2board-demo.mp4（1920x1080 / 30fps / 11 页 x 16 s = 2:56）
#
# 依赖：
#   - Microsoft Edge（或 Chrome）：无头模式截图，路径见 EDGE 变量
#   - ffmpeg：优先 PATH，找不到就用 imageio-ffmpeg 自带的二进制
#
# 用法：bash tools/make-demo-video.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${TMPDIR:-/tmp}/wish2board-video"
EDGE="${EDGE:-C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe}"
FF="${FF:-$(command -v ffmpeg || python -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')}"

PAGES=$(grep -c 'class="slide' "$ROOT/docs/demo-slides.html")
SLIDE_MS=16000
FPS=30
FRAMES=$(( SLIDE_MS / 1000 * FPS ))
FADE_OUT=$(python -c "print($SLIDE_MS/1000-0.6)")

rm -rf "$WORK"; mkdir -p "$WORK/site" "$WORK/frames" "$WORK/clips"
cp -r "$ROOT/docs/images" "$WORK/site/"
cp "$ROOT/docs/demo-slides.html" "$WORK/site/slides.html"
# 去掉翻页提示、进度条、页码：视频里不该出现播放器控制条
python - "$WORK/site/slides.html" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
s = s.replace("</body>", "<style>.hint,.bar,.foot{display:none!important}</style></body>")
open(p, "w", encoding="utf-8").write(s)
PY

# 1) 逐页截图：1280x720 @1.5x = 1920x1080，卡片正好铺满
W=$(cygpath -m "$WORK" 2>/dev/null || echo "$WORK")   # Windows 形态，给 Edge / ffmpeg 用
URL="file:///$W/site/slides.html"
for i in $(seq 1 "$PAGES"); do
  "$EDGE" --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
    --window-size=1280,720 --force-device-scale-factor=1.5 \
    --virtual-time-budget=3500 --screenshot="$W/frames/s$i.png" "$URL#$i" >/dev/null 2>&1
done

# 2) 每页一段：缓慢推近 1.000→1.057（先放大到 2040 宽，保证推近时不露出边），首尾各 0.6 s 淡入淡出
for i in $(seq 1 "$PAGES"); do
  "$FF" -y -loop 1 -i "$W/frames/s$i.png" -vf "\
scale=2040:1148:flags=lanczos,\
zoompan=z='min(1+0.00012*on,1.057)':d=$FRAMES:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=$FPS,\
fade=t=in:st=0:d=0.6,fade=t=out:st=$FADE_OUT:d=0.6,format=yuv420p" \
    -frames:v "$FRAMES" -c:v libx264 -preset veryfast -crf 20 "$W/clips/c$i.mp4" >/dev/null 2>&1
  echo "file '$W/clips/c$i.mp4'" >> "$WORK/list.txt"
done

# 3) 拼接 + 二次压缩（静态画面，CRF 26 约 10 MB）
"$FF" -y -f concat -safe 0 -i "$W/list.txt" -c copy -movflags +faststart "$W/raw.mp4" >/dev/null 2>&1
mkdir -p "$ROOT/docs/demo"
"$FF" -y -i "$W/raw.mp4" -c:v libx264 -preset slow -crf 26 -pix_fmt yuv420p \
  -movflags +faststart "$(cygpath -m "$ROOT/docs/demo/wish2board-demo.mp4")" >/dev/null 2>&1

ls -la "$ROOT/docs/demo/wish2board-demo.mp4"
"$FF" -i "$(cygpath -m "$ROOT/docs/demo/wish2board-demo.mp4")" -hide_banner 2>&1 | grep Duration || true
