#!/usr/bin/env bash
# 只重画原理图，并且保住 PCB。
#
# 背景：build.js 的 --force 会删掉 skill 自己拥有的目录（sch/ pcb/ panel/ .tmp/）。
# 用 --force --schematic-only 重画原理图时，pcb/ 会被一起删掉，.eprj3 里也不再登记
# PCB 文档，于是 drc.js 直接报 "no PCB"。这个脚本先备份 pcb/ 和 .eprj3，构建完再放回。
#
# 用法：bash tools/rebuild_sch_only.sh L M
set -u
SK="D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

for b in "$@"; do
  out="$ROOT/cases/$b/out"
  bak="$(mktemp -d)"
  [ -d "$out/pcb" ] && cp -a "$out/pcb" "$bak/pcb"
  cp -a "$out"/*.eprj3 "$bak/" 2>/dev/null

  node "$SK/build.js" --design "$ROOT/cases/$b/design.json" --dir "$out" \
    --force --schematic-only --allow-erc --allow-lint 2>&1 | tail -2

  if [ -d "$bak/pcb" ]; then
    rm -rf "$out/pcb"
    cp -a "$bak/pcb" "$out/pcb"
  fi
  cp -a "$bak"/*.eprj3 "$out/" 2>/dev/null
  rm -rf "$bak"

  node "$SK/eda.js" screenshot --dir "$out" --out "$out/shots" --doc sch >/dev/null 2>&1
  cp -f "$out/shots/P1.png" "$out/sch.png" 2>/dev/null
  cp -f "$out/shots/P1.png" "$out/shots/sch.png" 2>/dev/null
  echo "$b: schematic rebuilt, PCB restored"
done
