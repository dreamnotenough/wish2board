#!/usr/bin/env bash
# 录屏用一键演示：边跑边打印「现在该说什么」，画面能直接剪。
#
#   bash tools/demo.sh            # 全部跑（约 8 分钟）
#   bash tools/demo.sh A          # 只跑案例 A
#
# 输出同时写进 scratch/demo/<时间>/transcript.log，录完可直接对照剪视频。

set -u
set -o pipefail
cd "$(dirname "$0")/.." || exit 1

CASE="${1:-ALL}"
MODEL="${WISHBOARD_MODEL:-Qwen3.8-Flash (0.52x)}"
export LCEDA_PRO_CLI="${LCEDA_PRO_CLI:-D:/lceda-pro/lceda-pro.exe}"
export PYTHONIOENCODING=utf-8

STAMP=$(date +%Y%m%d-%H%M%S)
LOG_DIR="scratch/demo/$STAMP"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/transcript.log"
: > "$LOG"

say() { printf '\n\033[1;36m### %s\033[0m\n' "$*" | tee -a "$LOG"; }
run() { printf '\033[0;33m$ %s\033[0m\n' "$*" | tee -a "$LOG"; eval "$@" 2>&1 | tee -a "$LOG"; }

say "0. 环境自检：客户端在跑、CLI 能连上、skill 在"
run '"$LCEDA_PRO_CLI" doctor'
run 'python agent/selftest.py'

if [ "$CASE" = "ALL" ] || [ "$CASE" = "C" ]; then
  say "C. 不可行的愿望 —— 拒单也是能力（关键片段：十几秒给结论，不生成坏板）"
  run "python agent/pipeline.py --case cases/C --model \"$MODEL\""
fi

if [ "$CASE" = "ALL" ] || [ "$CASE" = "A" ]; then
  say "A. 一句话 → 可打样工程（约 3 分钟，画面可加速）"
  run "python agent/pipeline.py --case cases/A --model \"$MODEL\""
  say "A 的证据：网表 / 本地 DRC / 客户端 DRC / Gerber / BOM"
  run "python -c \"import json;r=json.load(open('cases/A/report.json',encoding='utf-8'));print(r['steps']['build']['gates']);print('local',r['steps']['drc_local']['errors'],'err');print('client',r['steps']['drc_client']['passed']);print(r['steps']['export']['files'])\""
fi

if [ "$CASE" = "ALL" ] || [ "$CASE" = "B" ]; then
  say "B. 改需求：频率降到 0.5 Hz、OUT 加测试点，板框和位置不许动"
  run "python agent/pipeline.py --case cases/B --model \"$MODEL\""
  say "B 的重点：只改了该改的（diff），锁定项 0 违规（lock）"
  run "python -c \"import json;r=json.load(open('cases/B/report.json',encoding='utf-8'));print(json.dumps(r['diff'],ensure_ascii=False,indent=1));print('lock',r['lock'])\""
fi

if [ "$CASE" = "ALL" ]; then
  say "多模型：同一愿望、同一校验，9 个模型 / 7 家厂商"
  run "python agent/matrix.py --case cases/A"
fi

say "结束。产物在 cases/*/out/（工程、Gerber、BOM、截图、两份 DRC 原始输出）"
say "本次日志：$LOG"
