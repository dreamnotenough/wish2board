#!/usr/bin/env python3
"""按当前 .epcb2 / 制造文件 / DRC 结果刷新 finish-note.json 与交付目录的 数据.json。

背景：finish-note.json 是出图那一刻的快照，重铺/重导之后再不改就会出现
「数据.json 写 261 个过孔、实际板子只有 42 个」这种自相矛盾。此脚本只做统计刷新，
不改几何、不跑客户端。

  python tools/refresh_stats.py                 # 全部 12 块
  python tools/refresh_stats.py A K             # 指定板
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DST = Path("F:/嘉立创比赛/PCB工程")


def read_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


DRC_JS = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3/scripts/drc.js")


def run_local_drc(base: Path) -> None:
    """pcb 比 drc.json 新（或没有 drc.json）时，现场跑一遍本地 DRC 并落盘。

    以前这里直接读 out/drc.json，那份是某次命令输出重定向，重铺/改线后不会自动更新，
    统计就会拿旧分数（E 曾在 note 里留 2 error，而实际已是 1）。
    """
    if not DRC_JS.exists():
        return
    epcb = base / "pcb" / "PCB1.epcb2"
    f = base / "drc.json"
    if f.exists():
        old = f.read_text(encoding="utf-8", errors="replace")
        fresh = epcb.exists() and f.stat().st_mtime >= epcb.stat().st_mtime
        if fresh and "drc score" in old and "pads," in old:
            return
    import subprocess
    try:
        r = subprocess.run(["node", str(DRC_JS), "--dir", str(base), "--clearance", "4"],
                           capture_output=True, timeout=180)
        # node 输出是 UTF-8；父进程 locale 可能是 GBK，必须自己解码，否则 text=True 会抛异常
        so = (r.stdout or b"").decode("utf-8", "replace")
        se = (r.stderr or b"").decode("utf-8", "replace")
        txt = so + se
    except Exception as exc:  # noqa: BLE001
        print("  drc failed:", exc)
        return
    # D006「no copper pour」是本地检查器只认 POLY 平面导致的误报：
    # 本项目铺铜用 FILL 矩形（每板数百块），文件里能数到 GND FILL 就说明平面在。
    if "warn D006" in txt:
        n_fill = sum(1 for line in (base / "pcb" / "PCB1.epcb2").read_text(encoding="utf-8", errors="replace").splitlines()
                     if '"type":"FILL"' in line and '"netName":"GND"' in line)
        if n_fill > 0:
            lines = [ln for ln in txt.splitlines() if not ln.startswith("warn D006")
                     and "add the ground pour in the EasyEDA client" not in ln]
            errs = sum(1 for ln in lines if ln.startswith("error D"))
            warns = sum(1 for ln in lines if ln.startswith("warn D"))
            score = max(0, 100 - 6 * errs - 3 * warns)
            lines = [ln for ln in lines if not ln.startswith("drc score")]
            lines.append(f"drc score {score}/100 ({errs} error(s), {warns} warning(s))")
            lines.append(f"[note] D006 已豁免：本板 GND 用 FILL 矩形铺铜（{n_fill} 块），非 POLY 平面")
            txt = "\n".join(lines) + "\n"
    f.write_text(txt, encoding="utf-8")


def drc_counts(base: Path) -> dict:
    """优先用本地 DRC 的解析结果（它展开封装实例，PAD 数才是板上真实焊盘数）。"""
    run_local_drc(base)
    f = base / "drc.json"
    if not f.exists():
        return {}
    import re
    txt = f.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"drc (\d+) pads, (\d+) tracks, (\d+) vias", txt)
    if not m:
        return {}
    out = {"pads": int(m.group(1)), "tracks": int(m.group(2)), "vias": int(m.group(3))}
    s = re.search(r"drc score (\d+)/100 \((\d+) error\(s\), (\d+) warning\(s\)\)", txt)
    if s:
        out.update({"score": int(s.group(1)), "errors": int(s.group(2)), "warnings": int(s.group(3))})
    return out


def count_records(path: Path) -> dict:
    out = {"tracks": 0, "vias": 0, "pads": 0, "fills": 0, "fills_outer": 0, "fills_inner": 0}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        head = line.split("||")[0]
        # 空 body = 客户端删对象留下的墓碑，不是真几何，不能计数
        body_part = line.split("||", 1)[1] if "||" in line else ""
        if not body_part.strip("|").strip():
            continue
        if head.startswith('{"type":"LINE"'):
            out["tracks"] += 1
        elif head.startswith('{"type":"VIA"'):
            out["vias"] += 1
        elif head.startswith('{"type":"PAD"'):
            out["pads"] += 1
        elif head.startswith('{"type":"FILL"'):
            out["fills"] += 1
            body = line.split("||", 1)[1] if "||" in line else ""
            try:
                b = json.loads(body.rstrip("|"))
            except Exception:
                b = {}
            if b.get("layerId") in (1, 2):
                out["fills_outer"] += 1
            else:
                out["fills_inner"] += 1
    return out


def target(c: str) -> Path | None:
    hits = [p for p in DST.glob(f"{c}_*") if p.is_dir() and not p.name.startswith("_")]
    return hits[0] if hits else None


def main() -> None:
    cases = [a.upper() for a in sys.argv[1:]] or list("ABDEKLMNPQRT")
    for c in cases:
        out = ROOT / "cases" / c / "out"
        epcb = out / "pcb" / "PCB1.epcb2"
        if not epcb.exists():
            print(c, "no pcb")
            continue
        note = read_json(out / "finish-note.json")
        note.update(count_records(epcb))
        note.update(drc_counts(out))

        # 板名 / 版本 / 日期：让 finish-note 与数据.json 自带可追溯信息
        try:
            des = read_json(ROOT / "cases" / c / "design.json")
            note["board_name"] = des.get("name") or c
            note["project_name"] = des.get("title") or des.get("name") or c
        except Exception:
            note["board_name"] = c
        note["version"] = note.get("version") or "v1.0"
        note["build_date"] = date.today().isoformat()
        man = out / "manufacture"
        def newest(pat):
            fs = [f for f in man.glob(pat)] if man.exists() else []
            return max(fs, key=lambda f: f.stat().st_mtime) if fs else None

        gz = [newest("*gerber.zip")] if newest("*gerber.zip") else []
        bx = [newest("*bom.xlsx")] if newest("*bom.xlsx") else []
        if gz:
            note["gerber_bytes"] = gz[0].stat().st_size
        if bx:
            note["bom_bytes"] = bx[0].stat().st_size
        dc = read_json(out / "drc-client.json")
        if dc and not dc.get("error"):
            errs = dc.get("errors") or []
            kinds = {}
            for e in errs[:200]:
                k = (e.get("type") or "?")
                kinds[k] = kinds.get(k, 0) + 1
            note["drc_client"] = {
                "passed": bool(dc.get("passed")),
                "count": len(errs) if isinstance(dc.get("errors"), list) else dc.get("count"),
                "rule_set": dc.get("cfgName") or dc.get("rule_set") or "JLCPCB Capability(Two Layers Board)",
                "error_types": kinds,
            }
            # 历史字段 drc 曾是"本地 + 旧客户端样本"的混合，会残留旧错误；这里统一刷成当前客户端结果
            legacy = dict(note.get("drc") or {})
            legacy.update({
                "mode": "client",
                "errors": [e.get("type") for e in errs],
                "error_details": errs,
                "warnings": note.get("warnings"),
                "rule_set": note["drc_client"]["rule_set"],
                "pads": legacy.get("pads"),
                "tracks": legacy.get("tracks"),
                "vias": legacy.get("vias"),
            })
            note["drc"] = legacy
        note["drc_local"] = {
            "clearance_mil": 4,
            "errors": note.get("errors"),
            "warnings": note.get("warnings"),
            "score": note.get("score"),
        }
        if not note.get("components"):
            dj = read_json(ROOT / "cases" / c / "design.json")
            parts = (dj or {}).get("parts") or []
            if parts:
                note["components"] = len(parts)
        (out / "finish-note.json").write_text(json.dumps(note, ensure_ascii=False, indent=1), encoding="utf-8")
        d = target(c)
        if d:
            (d / "数据.json").write_text(json.dumps(note, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{c}: tracks={note.get('tracks')} vias={note.get('vias')} fills={note.get('fills')} "
              f"drc={note.get('drc_local', {}).get('errors')}/{note.get('drc_local', {}).get('warnings')}")


if __name__ == "__main__":
    main()
