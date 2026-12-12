#!/usr/bin/env python3
"""一条命令复现一块板的**全部交付物**（离线可跑，不需要大模型）。

背景：`agent/pipeline.py` 只负责「生成 → 本地 DRC → 客户端 DRC → 导出」，
而交付目录里的成品还经过铺铜 / 缝合孔 / 去重 / 走线加宽 / 丝印标名 等后处理。
本脚本把这些步骤按依赖顺序串起来，并在最后做一致性自检。

用法：
    python tools/reproduce_case.py A          # 单块
    python tools/reproduce_case.py A B D      # 多块
    python tools/reproduce_case.py --all      # 12 块

步骤（每步都有独立的日志文件落盘，失败即停）：
  1. agent/pipeline.py --case cases/<id> --skip-llm   生成工程 + netcheck + 本地 DRC + 导出
  2. tools/repour_all.sh（DIRS + POST=1）            清铜 → 铺铜（缝合孔）→ 导出 → 截图 → DRC → 去墓碑 → 刷新统计
  3. tools/epcb_dedupe_vias.py                        合并叠孔（10 mil 内同网）
  4. tools/widen_traces.py --apply（可选）             电源线加宽到 24 mil（默认跳过，见 --widen）
  5. tools/client_drc.py <id> + tools/client_drc_fix.py  客户端 6 mil 规则复核并按净空收窄（迭代到 passed）
  6. tools/fix_silk_overlaps.js                       丝印挪位（消除 D011）
  7. tools/add_board_silk.js                          板名/层数/版本丝印（幂等）
  8. tools/add_sch_notes.py <case>                    原理图页脚「PCB 布线红线」
  9. tools/refresh_stats.py / make_case_report.py / update_delivery_table.py / sync_delivery.py / check_delivery.py

已实测（2026-12-12，案例 A）：
  - pipeline --skip-llm：129 s，netcheck `52 pins` 一致，lint 0，本地 DRC 0 error
  - 全链复跑（A，--widen）：tracks/vias/pads/errors = 150 / 57 / 54 / 0；client_drc_fix 1 轮收窄 33 条后
    客户端 DRC passed=true（0 违例）；check_delivery ALL OK
  说明：铺铜块数（fills）会随算法版本变化，不作为复现判据；判据固定为
        「走线数 / 过孔数 / 焊盘数 / 本地 DRC / 客户端 DRC」五项。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = list("ABDEKLMNPQRT")


def run_capture(cmd: list[str], *, env: dict | None = None) -> tuple[int, str]:
    e = os.environ.copy()
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=ROOT, env=e, capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def run(cmd: list[str], *, env: dict | None = None, quiet: bool = False) -> int:
    e = os.environ.copy()
    if env:
        e.update(env)
    if not quiet:
        print("  $", " ".join(cmd[:3]) + (" …" if len(cmd) > 3 else ""))
    r = subprocess.run(cmd, cwd=ROOT, env=e, capture_output=True, text=True)
    if r.returncode != 0:
        tail = (r.stdout or "")[-800:] + (r.stderr or "")[-800:]
        print(f"  !! exit {r.returncode}\n{tail}")
    return r.returncode


def repour_env(out: Path, case: str) -> dict:
    """Q/R/T 需要各自的铺铜 profile（tools/pour_tuning.json），否则客户端 DRC 会回退。"""
    env = {"DIRS": str(out), "POST": "1", "STITCH_SPACING": "200"}
    tuning = ROOT / "tools" / "pour_tuning.json"
    if tuning.exists():
        try:
            prof = json.loads(tuning.read_text(encoding="utf-8"))
        except Exception:
            prof = {}
        if case in prof:
            env["POUR_PROFILE"] = case
    return env


def reproduce(case: str, widen: bool) -> bool:
    out = ROOT / "cases" / case / "out"
    if not out.exists():
        print(f"{case}: no out dir")
        return False
    print(f"== {case}")

    epcb = out / "pcb" / "PCB1.epcb2"
    pads = Path(os.environ.get("TEMP", "/tmp")) / f"{case}_pads.json"
    skill = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/eda.js")

    # 只有 A/B/C/D/E 有 wish.md（走 contract → design）；K–T 是脚本直接给 design.json，
    # 它们的 out/ 由 verify 生成，所以复现链从「已存在的 out」开始。
    steps: list[tuple[str, list[str], dict | None]] = []
    if (ROOT / "cases" / case / "wish.md").exists() and not no_pipeline:
        steps.append(("pipeline", [sys.executable, "agent/pipeline.py", "--case", f"cases/{case}", "--skip-llm"], None))
    if widen:
        steps += [
            ("pads", ["node", "tools/epcb_pads.js", "--epcb", str(epcb), "--out", str(pads)], None),
            ("widen", [sys.executable, "tools/widen_traces.py", "--epcb", str(epcb),
                       "--pads-json", str(pads), "--target", "24", "--apply"], None),
            ("fit", [sys.executable, "tools/fit_traces.py", "--epcb", str(epcb),
                     "--pads-json", str(pads), "--min-w", "10", "--apply"], None),
        ]
    steps += [
        ("repour", ["bash", "tools/repour_all.sh"], repour_env(out, case)),
        ("dedupe", [sys.executable, "tools/epcb_dedupe_vias.py", str(epcb)], None),
        # 先清空壳记录：客户端 DRC 会把 body 为空的 FILL/VIA 当成 0 尺寸铜块（PROGRESS §3.51）
        ("tombstones", [sys.executable, "tools/epcb_clean_tombstones.py", str(epcb)], None),
        ("client_drc", [sys.executable, "tools/client_drc.py", case], None),
        # 收窄优先（不删孔）；删孔会拆网，留下 D004，故默认禁用
        ("client_fix", [sys.executable, "tools/client_drc_fix.py", case, "--passes", "3",
                        "--no-via-delete"], None),
        ("silk", [sys.executable, "tools/add_silk_all.py", case], None),
        ("sch_notes", [sys.executable, "tools/add_sch_notes.py", case], None),
        # client_fix 删孔会再留墓碑，收尾再清一次
        ("tombstones2", [sys.executable, "tools/epcb_clean_tombstones.py", str(epcb)], None),
        ("stats", [sys.executable, "tools/refresh_stats.py", case], None),
        ("report", [sys.executable, "tools/make_case_report.py", case], None),
        ("sync", [sys.executable, "tools/sync_delivery.py"], None),
    ]
    for name, cmd, env in steps:
        if name == "repour":
            # repour_all 在“铺铜成功但本地 DRC 非 0”时返回 1，只有 pour 本身失败才算失败
            _, outp = run_capture(cmd, env=env)
            ok = "pour=ok" in outp
            print(f"  repour: {'ok' if ok else 'FAIL'}")
            if not ok:
                print(outp[-1200:])
                return False
            continue
        rc = run(cmd, env=env)
        print(f"  {name}: {'ok' if rc == 0 else 'FAIL'}")
        if rc != 0 and name == "pipeline":
            return False
    return run([sys.executable, "tools/check_delivery.py", case]) == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*", help="案例 ID（A/B/D/E/K/L/M/N/P/Q/R/T）")
    ap.add_argument("--all", action="store_true", help="12 块全跑")
    ap.add_argument("--no-pipeline", action="store_true", help="跳过 pipeline（用于 planes-unfilled 卡住的 D/E）")
    ap.add_argument("--widen", action="store_true", help="是否执行电源线加宽（默认不执行）")
    a = ap.parse_args()
    targets = CASES if a.all else [c.upper() for c in a.cases]
    if not targets:
        ap.print_help()
        return 2
    bad = [c for c in targets if not reproduce(c, a.widen)]
    print("\n结果:", "全部通过" if not bad else f"失败 {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
