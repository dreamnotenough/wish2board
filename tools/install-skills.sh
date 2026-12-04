#!/usr/bin/env bash
# 固定版本安装本次使用的 4 个官方 skill（可复现评审环境）
set -euo pipefail
DEST="${1:-$HOME/.claude/skills}"
mkdir -p "$DEST"
for repo in easyeda-cli-skill easyeda-eprj3-skill easyeda-format-skill easyeda-enhanced-schematic-skill; do
  name="${repo%-skill}"
  echo "install $repo -> $DEST/$name"
  rm -rf "$DEST/$name"
  git clone --depth 1 "https://github.com/easyeda/$repo.git" "$DEST/$name"
done
ls -1 "$DEST"
