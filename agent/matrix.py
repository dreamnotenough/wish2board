"""多模型兼容矩阵：同一份愿望、同一个解析器、只换模型，逐家留证。

赛事要求「同一作品版本 + 同一组测试样例」逐家跑，这里就是那张表的生成器。
判定标准只有一条：能否把愿望解析成**通过校验**的契约（不通过记录错误原因）。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import parse

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]

VENDORS = {
    "Qwen3.8-Flash (0.52x)": "阿里通义（DashScope 兼容口）",
    "Qwen3.8-Max (4.80x)": "阿里通义（DashScope 兼容口）",
    "GLM-5.3-Flash (0.32x)": "智谱 GLM",
    "GLM-5.3 (3.20x)": "智谱 GLM",
    "Kimi-K2.7 (2.60x)": "月之暗面 Kimi",
    "Deepseek-V4-Pro (3.60x)": "DeepSeek",
    "MiniMax-M3 (1.84x)": "MiniMax",
    "MiniMax-M4 (2.00x)": "MiniMax",
    "MiniMax-M3.1-Flash (1.84x)": "MiniMax",
    "Mimo-V2.6-Flash (0.40x)": "小米 Mimo",
    "GLM-5.4 (3.20x)": "智谱 GLM",
    "Qwen4-Max (4.00x)": "阿里通义（DashScope 兼容口）",
    "DeepSeek-V4.1-Flash 1017(1.20x)": "DeepSeek",
    "Mimo-V2.6-Pro (1.20x)": "小米 Mimo",
    "Prime-Sol (2.00x)": "Prime",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="cases/A")
    ap.add_argument("--models", nargs="*", default=list(VENDORS))
    ap.add_argument("--out", default="agent/matrix")
    args = ap.parse_args()

    case = (ROOT / args.case).resolve()
    wish = (case / "wish.md").read_text(encoding="utf-8").strip()
    out = (ROOT / args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for model in args.models:
        t0 = time.time()
        rec = {"model": model, "vendor": VENDORS.get(model, "未知"),
               "case": case.name, "ok": False, "errors": "", "latency_s": None,
               "tokens": None, "blocks": "", "sec": None}
        try:
            got = parse.parse(wish, model)
            c = got["contract"]
            rec.update(ok=True, latency_s=got["trace"][0]["latency_s"],
                       tokens=got["trace"][0].get("tokens"),
                       blocks=",".join(c["blocks"]))
        except Exception as exc:  # noqa: BLE001 - 失败原因要原样留档
            rec["errors"] = str(exc)[:300]
            try:
                rec["latency_s"] = None
            except Exception:
                pass
        rec["sec"] = round(time.time() - t0, 1)
        rows.append(rec)
        print(f"[{'PASS' if rec['ok'] else 'FAIL'}] {model}  {rec['sec']}s  {rec['errors'][:80]}")

    with (out / "matrix.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "matrix.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")

    passed = sum(1 for r in rows if r["ok"])
    lines = ["| 厂商 | 模型（含版本） | 解析 | 首答时延 | tokens | 结论 |",
             "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append("| {} | `{}` | {} | {} | {} | {} |".format(
            r["vendor"], r["model"], "PASS" if r["ok"] else "FAIL",
            f"{r['latency_s']}s" if r["latency_s"] else "-", r["tokens"] or "-",
            "契约合格" if r["ok"] else "不通过：" + r["errors"].split("；")[0][:60]))
    (out / "matrix.md").write_text(
        f"# 多模型实测矩阵（{case.name}）\n\n"
        f"样例：`{case.relative_to(ROOT)}/wish.md`；判定：解析出的契约必须通过 `agent/contract.py` 校验。\n\n"
        + "\n".join(lines) + f"\n\n通过 {passed}/{len(rows)}。\n", encoding="utf-8")
    print(f"\n通过 {passed}/{len(rows)}，明细见 {out/'matrix.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
