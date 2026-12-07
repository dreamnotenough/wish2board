#!/usr/bin/env python
"""
校验「外部 Agent 宿主」（如 Trae / Claude Code / Codex）产出的契约文件。

用途：赛事要求「每家厂商注明模型名称及版本，并附测试样例、预期结果及运行命令」。
本脚本就是那条「运行命令」——它只做确定性校验，不调用任何模型，因此谁的产出都能查。

用法：
    python agent/check_contract.py cases/trae/<file>.json --case A
    python agent/check_contract.py cases/trae/<file>.json --case A --json out.json

退出码：0 通过，1 不通过（便于 CI/录屏时看结果）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as C  # noqa: E402
import library as L  # noqa: E402

# 每个案例的预期结果（与 README「三个案例的预期结果」一致）
EXPECT = {
    "A": {"blocks": ["usb-c-sink", "li-charger", "timer-555", "led-driver"],
          "freq": (0.9, 1.1), "budget_max": 15, "layers": 2},
    "B": {"blocks": ["usb-c-sink", "li-charger", "timer-555", "led-driver", "test-point"],
          "freq": (0.4, 0.6), "budget_max": 15, "layers": 2},
    "C": None,  # 案例 C 期望的是拒单，不该有契约
}


def load_contract(path: Path):
    raw = path.read_text(encoding="utf-8")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    data = json.loads(raw)
    # 兼容三种写法：裸契约 / {"contract": {...}} / {"ok":true,"contract":{...}}
    for key in ("contract", "wish", "data"):
        if isinstance(data, dict) and key in data and isinstance(data[key], dict):
            data = data[key]
            break
    return data, digest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--case", default="A", choices=sorted(EXPECT))
    ap.add_argument("--json", dest="json_out")
    args = ap.parse_args()

    path = Path(args.path)
    if not path.exists():
        print(f"FAIL  文件不存在: {path}")
        return 1

    expect = EXPECT[args.case]
    if expect is None:
        print("案例 C 的预期结果是「拒单」：请用 `python agent/pipeline.py --case cases/C` 验证，本脚本不适用。")
        return 1

    data, digest = load_contract(path)
    problems = C.validate(data)
    normalized = C.normalize(data)

    checks = []
    checks.append(("白名单字段", not problems, problems or "字段与取值全部合法"))

    blocks = list(normalized.get("blocks") or [])
    missing = [b for b in expect["blocks"] if b not in blocks]
    unknown = [b for b in blocks if b not in L.BLOCKS]
    checks.append(("功能块覆盖", not missing and not unknown,
                   f"缺少 {missing} / 未知 {unknown}" if (missing or unknown) else ", ".join(blocks)))

    plain = [b for b in blocks if L.BLOCKS.get(b, {}).get("verify") != "proven"]
    checks.append(("只用已验证块", not [b for b in plain if b not in ("test-point",)],
                   f"非 proven: {plain}" if plain else "全部 proven（test-point 为 draft，案例 B 允许）"))

    freq = float(normalized.get("frequency_hz") or 0)
    lo, hi = expect["freq"]
    checks.append(("频率在预期区间", lo <= freq <= hi, f"{freq} Hz（期望 {lo}–{hi}）"))

    budget = float(normalized.get("budget_cny") or 0)
    checks.append(("预算不超", 0 < budget <= expect["budget_max"], f"{budget} 元（上限 {expect['budget_max']}）"))

    layers = int(normalized.get("layers") or 0)
    checks.append(("层数匹配", layers == expect["layers"], f"{layers} 层"))

    ok = all(passed for _, passed, _ in checks)
    print(f"文件      : {path}  (sha256:{digest})")
    print(f"案例      : {args.case}")
    print(f"契约指纹  : {normalized.get('name')} / {freq} Hz / {budget} 元 / {layers} 层")
    print("-" * 58)
    for label, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {label:<12} {detail}")
    print("-" * 58)
    print("结论      :", "通过（可用于兼容性记录）" if ok else "不通过")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "file": str(path), "sha256": digest, "case": args.case, "ok": ok,
            "checks": [{"name": n, "ok": p, "detail": d} for n, p, d in checks],
            "contract": normalized,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON      : {args.json_out}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
