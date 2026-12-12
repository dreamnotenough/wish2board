#!/usr/bin/env python3
"""泪滴 + 重铺 两步走：清铺铜 → 补泪滴（拿到 bbox）→ 铺铜（泪滴当障碍）→ DRC。

用法：python tools/teardrop_repour.py A [B ...]
"""
from __future__ import annotations
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("D:/DeepSeekHarness/dsh-home/skills/easyeda-eprj3")
CLI = "D:/lceda-pro/lceda-pro.exe"


def run(d: Path, script: Path, pcb: bool = True) -> str:
    cmd = ["node", str(SKILL / "scripts/eda.js"), "run", "--dir", str(d), "--file", str(script)]
    if pcb:
        cmd.append("--pcb")
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**__import__("os").environ, "LCEDA_PRO_CLI": CLI})
    return r.stdout + r.stderr


def boxes_of(text: str) -> list:
    """eda.js 把脚本返回值打成 JSON；泪滴 bbox 在 value.boxes 里。"""
    m = re.findall(r"BOXES=(\[.*?\])", text)
    if m:
        return json.loads(m[-1])
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        return []
    try:
        doc = json.loads(text[a:b + 1])
    except Exception:
        return []
    return ((doc.get("value") or {}).get("boxes")) or []


def profile(c: str) -> dict:
    import importlib.util
    spec = importlib.util.spec_from_file_location("pp", ROOT / "tools" / "pour_profile.py")
    return {}


def main() -> int:
    for c in sys.argv[1:] or ["A"]:
        d = ROOT / "cases" / c / "out"
        des = json.loads((ROOT / "cases" / c / "design.json").read_text(encoding="utf-8"))
        bw, bh = des["board"]["width"], des["board"]["height"]
        print(f"== {c} clear/stitch 按 pour_tuning 表")
        run(d, ROOT / "tools" / "clear_fills.js")
        targs = {"minAllowed": float(os.environ.get("TEAR_MIN_ALLOWED", "5"))}
        tjs = d / "run_tear.js"
        tjs.write_text("const __ARGS = " + json.dumps(targs) + ";\n" + (ROOT / "tools" / "teardrops.js").read_text(encoding="utf-8"), encoding="utf-8")
        out = run(d, tjs)
        tjs.unlink(missing_ok=True)
        boxes = boxes_of(out)
        print(f"   teardrops boxes={len(boxes)}")
        if not boxes:
            print("   !! 没有泪滴，跳过重铺"); continue
        tun = json.loads((ROOT / "tools" / "pour_tuning.json").read_text(encoding="utf-8")).get(c, {})
        clear = tun.get("clear", 16)
        extra = tun.get("extra", tun.get("pad_extra", 0))
        extra_net = tun.get("extra_net", tun.get("pad_extra_net", ""))
        sp = tun.get("stitch", 100)
        args = {"w": bw, "h": bh, "grid": 10, "clear": clear,
                "thermalRing": 10, "thermalSpoke": 8, "padExtra": extra,
                "padExtraNetRaw": extra_net, "tearBoxes": boxes,
                "stitch": {"spacing": sp, "drill": 12, "diameter": 24, "margin": 2}}
        tmp = d / "run_pour_tear.js"
        tmp.write_text("const __ARGS = " + json.dumps(args) + ";\n" + (ROOT / "tools" / "pour_fill.js").read_text(encoding="utf-8"), encoding="utf-8")
        res = run(d, tmp)
        tmp.unlink(missing_ok=True)
        (d / "pour-tear.json").write_text(res, encoding="utf-8")
        ok = '"ok": true' in res or '"ok":true' in res
        print(f"   pour ok={ok}")
        subprocess.run(["node", str(SKILL / "scripts/drc.js"), "--dir", str(d), "--clearance", "4"],
                       capture_output=True, text=True)
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "client_drc.py"), c],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("   " + (r.stdout.strip().splitlines() or ["<no drc>"])[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
