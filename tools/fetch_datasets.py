#!/usr/bin/env python3
"""下载公开的 PCB / EDA 数据集到本地（可复现）。

用法:
    python tools/fetch_datasets.py --root "F:/嘉立创比赛/datasets"            # 下载缺失的
    python tools/fetch_datasets.py --root ... --verify-only                   # 只校验

每个条目都带 sha256；已存在且校验通过就跳过，不重复下载。
数据不进仓库（体积大、许可各异），仓库里只留本脚本与 docs/datasets-downloaded.md。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time
import urllib.request

SOURCES = [
    {
        "name": "pcb-defect-segmentation / test",
        "url": "https://hf-mirror.com/datasets/keremberke/pcb-defect-segmentation/resolve/main/data/test.zip",
        "path": "hf/pcb-defect-segmentation/test.zip",
        "sha256": "fcbbfde72b63afe9883ea2240b23cd2a3eede24dab3ea150a28067c0c8bf653f",
        "bytes": 1719625,
        "license": "CC BY 4.0（HF 数据集卡片）",
        "note": "36 张 PCB 缺陷图 + COCO 分割标注，4 类：dry_joint / incorrect_installation / pcb_damage / short_circuit",
    },
    {
        "name": "pcb-defect-segmentation / valid",
        "url": "https://hf-mirror.com/datasets/keremberke/pcb-defect-segmentation/resolve/main/data/valid.zip",
        "path": "hf/pcb-defect-segmentation/valid.zip",
        "sha256": "abd5cf5ff9e276f2362f34418b82c7c251dd655af70a9e1a6d8b2f5ab0c8461d",
        "bytes": 1278204,
        "license": "CC BY 4.0",
        "note": "25 张 + 同格式标注",
    },
    {
        "name": "PCB-Layout（预览与说明）",
        "url": "https://hf-mirror.com/datasets/Warren-wzw/PCB-Layout/resolve/main/README.md",
        "path": "hf/PCB-Layout/README.md",
        "sha256": "0397aeed8f8a1d2cd861a354a650e771fe8d4c1809c286ebc8640be8aed3ba18",
        "bytes": 4688,
        "license": "见 HF 数据集卡片",
        "note": "全量 zip 3.5 GB，本机只取说明与两张预览图，按需再下",
    },
    {
        "name": "PCB-Layout / preview 10_0_0",
        "url": "https://hf-mirror.com/datasets/Warren-wzw/PCB-Layout/resolve/main/assets/preview/PCB/10_0_0.png",
        "path": "hf/PCB-Layout/10_0_0.png",
        "sha256": "d66199307fa778dc4f7b9c8adb07c91f9dfb3dceabe31cf84745db9a9cb30033",
        "bytes": 9115368,
        "license": "见 HF 数据集卡片",
        "note": "布局样例预览（1080p 级）",
    },
    {
        "name": "OmniLayout-Benchmark（代码与清单）",
        "url": "https://codeload.github.com/AAAAAiden/OmniLayout-Benchmark/zip/refs/heads/main",
        "path": "github/OmniLayout-Benchmark.zip",
        "sha256": "4fc68f4d3b0134a9acf0f6e2b876077bd8c70400527d29790a20fbb8c42f360f",
        "bytes": 1556156,
        "license": "MIT（代码）；数据已撤下待许可复核",
        "note": "PCB 布局基准：1,681 个 EAGLE 板派生图（数据暂不公开），仓库里是预处理与几何评估代码",
    },
    {
        "name": "DeepPCB（经典缺陷数据集）",
        "url": "https://codeload.github.com/tangsanli5201/DeepPCB/zip/refs/heads/master",
        "path": "github/DeepPCB.zip",
        "sha256": "188ce2f58e0d53081ef8559263e34d745ac1d5e2f46e875002f5de68d8cc43dd",
        "bytes": 91004517,
        "license": "见仓库 LICENSE",
        "note": "1,500 对模板/待检图 + 1,504 个标注 txt，6 类缺陷（open/short/mousebite/spur/copper/pinhole）",
    },
]


def sha256_of(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(item: dict, root: pathlib.Path) -> dict:
    dest = root / item["path"]
    if dest.exists() and dest.stat().st_size == item["bytes"]:
        if sha256_of(dest) == item["sha256"]:
            return {"name": item["name"], "status": "cached", "path": str(dest), "bytes": item["bytes"]}
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(item["url"], headers={"User-Agent": "Mozilla/5.0"})
    h = hashlib.sha256()
    n = 0
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            f.write(b)
            h.update(b)
            n += len(b)
    ok = h.hexdigest() == item["sha256"]
    return {"name": item["name"], "status": "ok" if ok else "SHA-MISMATCH",
            "path": str(dest), "bytes": n, "secs": round(time.time() - t0, 1),
            "sha256": h.hexdigest()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="F:/嘉立创比赛/datasets", help="数据落盘根目录（不进仓库）")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    rows = []
    bad = 0
    for item in SOURCES:
        if args.verify_only:
            dest = root / item["path"]
            ok = dest.exists() and dest.stat().st_size == item["bytes"] and sha256_of(dest) == item["sha256"]
            rows.append({"name": item["name"], "status": "ok" if ok else "missing", "path": str(dest)})
            bad += 0 if ok else 1
            continue
        r = download(item, root)
        rows.append(r)
        bad += 0 if r["status"] in ("ok", "cached") else 1
    (root / "manifest.json").write_text(json.dumps({"root": str(root), "items": SOURCES, "results": rows},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(f"{r['status']:<12} {r['name']:<32} {r.get('bytes', 0)/1e6:8.1f} MB  {r['path']}")
    print("manifest:", root / "manifest.json")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
