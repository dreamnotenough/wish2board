"""一条命令跑完一个案例：解析 → 判可行 → 组合 → 生成/DRC/导出 → 出报告。

    python agent/pipeline.py --case cases/A --model "Qwen3.8-Flash (0.52x)"
    python agent/pipeline.py --case cases/B --skip-llm

产物都落在 cases/<id>/：
    wish.md        人写的需求
    contract.json  解析出的契约（含解析耗时）
    refusal.json   拒单理由与替代方案（仅 C）
    design.json    组合出的设计
    diff.json      改版差异与 lock 比对（仅 B）
    report.json    验收汇总（build / 两次 DRC / 导出 / 截图）
"""

from __future__ import annotations

import argparse
import json
import sys
import time

try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass
from pathlib import Path

import compose
import parse
import power
import report_html
import verify

ROOT = Path(__file__).resolve().parents[1]


def dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(case_dir: Path, model: str, skip_llm: bool, do_verify: bool) -> dict:
    wish = (case_dir / "wish.md").read_text(encoding="utf-8-sig").strip()
    # 离线复跑（--skip-llm）写到 replay/，绝不覆盖上一次真实运行留下的 contract/refusal/out
    dst = (case_dir / "replay") if skip_llm else case_dir
    dst.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    # 旧结果移入独立目录，避免这次拒单或异常时误读上次的成功报告。
    if skip_llm:
        history = dst / ("previous-" + str(time.time_ns()))
        for item in ("report.json","refusal.json","power.json","design.json","diff.json","out"):
            previous = dst / item
            if previous.exists():
                history.mkdir(exist_ok=True)
                previous.rename(history/item)

    if skip_llm:
        got = json.loads((case_dir / "contract.json").read_text(encoding="utf-8-sig"))
        model = got.get("model", "未记录")
        contract, trace = got["contract"], got.get("trace", [])
    else:
        got = parse.parse(wish, model)
        contract, trace = got["contract"], got["trace"]
    if skip_llm:
        import contract as schema
        errors = schema.validate({k:v for k,v in contract.items() if k!="usb_pair"})
        if errors:
            raise ValueError("契约校验未通过，"+"，".join(errors))
        contract = schema.normalize(contract)
    dump(dst / "contract.json",
         got if skip_llm else {"wish": wish, "model": model, "trace": trace, "contract": contract})

    feasible = compose.check_feasible(contract)
    if not feasible["ok"]:
        refusal = {"case":case_dir.name, "status": "refused", "reasons": feasible["reasons"],
                   "alternatives": feasible["alternatives"], "contract": contract,
                   "model": model, "sec": round(time.time() - t0, 1)}
        dump(dst / "refusal.json", refusal)
        report_html.build_html(dst)
        return refusal

    built = compose.compose(contract)
    dump(dst / "design.json", built["design"])
    dump(dst / "diff.json", {"diff": built["diff"], "lock": built["lock_report"]})
    if built["lock_report"]["checked"] and not built["lock_report"]["ok"]:
        return {"status": "lock-violated", "lock": built["lock_report"], "diff": built["diff"]}

    # 电源与偏置核算：网表/DRC 管不到工作点，这一层用确定性公式先算一遍
    pw = power.check(built["design"], contract)
    dump(dst / "power.json", pw)
    if not pw["ok"]:
        failed = {"status": "power-failed", "case": case_dir.name, "model": model,
                  "contract": contract, "power": pw, "diff": built["diff"],
                  "message": pw["summary"], "sec": round(time.time() - t0, 1)}
        dump(dst / "report.json", failed)
        report_html.build_html(dst)
        return failed

    if not do_verify:
        return {"status": "composed", "diff": built["diff"], "lock": built["lock_report"]}

    out = dst / "out"
    report = verify.verify(dst / "design.json", out, name=f"wishboard-{case_dir.name}")
    report["override"] = got.get("override","")
    report["case"] = case_dir.name
    report["model"] = model
    report["contract"] = contract
    report["diff"] = built["diff"]
    report["lock"] = built["lock_report"]
    report["power"] = pw
    report["parse_trace"] = trace
    report["sec"] = round(time.time() - t0, 1)
    dump(dst / "report.json", report)
    report_html.build_html(dst)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--model", default="Qwen3.8-Flash (0.52x)")
    ap.add_argument("--skip-llm", action="store_true", help="直接用已有的 contract.json")
    ap.add_argument("--no-verify", action="store_true", help="只到组合，不生成工程")
    args = ap.parse_args()

    case_dir = (ROOT / args.case).resolve() if not Path(args.case).is_absolute() else Path(args.case)
    res = run(case_dir, args.model, args.skip_llm, not args.no_verify)
    print(json.dumps({k: v for k, v in res.items()
                      if k in ("status", "sec", "reasons", "alternatives", "lock")},
                     ensure_ascii=False, indent=2))
    if res.get("status") == "ok":
        steps = res["steps"]
        print(f"build: {steps['build']['gates']}")
        print(f"drc_local: errors={steps['drc_local']['errors']} score={steps['drc_local']['score']}")
        print(f"drc_client: passed={steps['drc_client']['passed']} cfg={steps['drc_client']['cfg']}")
        print(f"export: {steps['export']['files']}")
    return 0 if res.get("status") in ("ok", "refused", "composed") else 1


if __name__ == "__main__":
    sys.exit(main())
