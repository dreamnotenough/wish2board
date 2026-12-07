#!/usr/bin/env bash
# 用剪映专业版生成「可编辑工程」：11 段画面 + 旁白 + 字幕，全部落在时间线上。
#
# 前置：
#   1) python tools/make_voiced_video.py   # 先生成 clips/s01..s11.mp4 与 vo/narration.mp3|srt
#   2) pip install jianying-tool           # 0.5.0 起支持 11.x 原生草稿
#   3) 剪映已安装（本机 F:\JianyingPro，11.6.0.14552）
#
# 用法：
#   bash tools/make_jianying_draft.sh                 # 默认草稿名 "WishBoard 演示 v2"
#   bash tools/make_jianying_draft.sh "我的草稿名"
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NAME="${1:-WishBoard 演示 v2}"

# 剪映安装与草稿根目录（按本机实际路径覆盖，避免工具猜错）
export JIANYING_INSTALL_ROOT="${JIANYING_INSTALL_ROOT:-F:/JianyingPro}"
export JIANYING_DRAFT_ROOT="${JIANYING_DRAFT_ROOT:-E:/剪映/JianyingPro Drafts}"
export JY_INSTALL_DIR="${JY_INSTALL_DIR:-$JIANYING_INSTALL_ROOT/11.6.0.14552}"
export PYTHONIOENCODING=utf-8

WORK="${VO_WORK:-$TEMP/wish2board-vo}"
CLIPS="$WORK/clips"
NARR="$ROOT/docs/demo/vo/narration.mp3"
SRT="$ROOT/docs/demo/vo/narration.srt"

[ -d "$CLIPS" ] || { echo "缺少 $CLIPS：先跑 python tools/make_voiced_video.py"; exit 1; }
[ -f "$NARR" ] || { echo "缺少 $NARR"; exit 1; }
[ -f "$SRT" ] || { echo "缺少 $SRT"; exit 1; }

echo "== probe"
jianying probe

echo "== create $NAME"
jianying create --name "$NAME" --video "$CLIPS/s01.mp4" --width 1920 --height 1080

for i in 02 03 04 05 06 07 08 09 10 11; do
  echo "== append s$i"
  jianying append-video --draft "$NAME" --track main_video --video "$CLIPS/s$i.mp4" >/dev/null
done

echo "== narration"
jianying append-audio --draft "$NAME" --audio "$NARR" --target-start 0 >/dev/null

echo "== subtitles"
jianying subtitle --draft "$NAME" --srt "$SRT" >/dev/null

echo "== done: $JIANYING_DRAFT_ROOT/$NAME"
echo "   打开剪映 → 首页找到「$NAME」→ 右上角「导出」"
