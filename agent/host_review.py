"""复核三道需求解析题。默认重放原始答复，也可测试新模型返回的 JSON 文件。"""
import json
import sys
from pathlib import Path

from contract import validate

DATA = Path(__file__).resolve().parents[1] / "datasets/hosts"
HOSTS = {
    "dsh": "DeepSeek Harness · DeepSeek-V4.1-Flash Max",
    "trae": "TRAE CN · Seed-Code",
    "wb": "WorkBuddy · GLM-5.3-Flash 首轮",
    "wb2": "WorkBuddy · GLM-5.3-Flash 补充约定后",
}
EXPECTED = [
    (["usb-c-sink", "li-charger", "timer-555", "led-driver"], 1, 15, 2, []),
    (["usb-c-sink", "timer-555", "led-driver", "test-point"], 4, 12, 4, ["board_outline"]),
    (["timer-555", "led-driver"], 0.5, 8, 2, ["mount_holes", "part_placement"]),
]
FIELDS = ("blocks", "frequency_hz", "budget_cny", "layers", "lock")


def grade(rows):
    if not isinstance(rows, list) or len(rows) != len(EXPECTED):
        raise ValueError("应为按甲、乙、丙顺序排列的三个对象")
    results = []
    for item, target in zip(rows, EXPECTED):
        errors = validate(item)
        if not errors:
            if not item["name"].strip():
                errors.append("名称不能为空")
            if set(item) != {"name", *FIELDS}:
                errors.append("字段集合与题目不一致")
            for key, answer in zip(FIELDS, target):
                actual = item.get(key)
                if isinstance(answer, list) and isinstance(actual, list):
                    if sorted(actual) != sorted(answer):
                        missing = sorted(set(answer) - set(actual))
                        extra = sorted(set(actual) - set(answer))
                        errors.append(f"{key} 缺少 {missing}，多出 {extra}" if missing or extra else f"{key} 存在重复项")
                elif actual != answer:
                    errors.append(f"{key} 应为 {answer}，收到 {actual}")
        results.append(errors)
    return results


def review(file):
    rows = json.loads(file.read_text(encoding="utf-8-sig"))
    results = grade(rows)
    score = sum(not messages for messages in results)
    print(HOSTS.get(file.stem, file.name), f"{score}/3")
    for case, messages in zip("甲乙丙", results):
        print(" ", case, "、".join(messages) or "通过")
    return score


if __name__ == "__main__":
    try:
        if len(sys.argv) > 1:
            scores = [review(Path(f)) for f in sys.argv[1:]]
            sys.exit(0 if all(score == 3 for score in scores) else 1)
        # 复测不覆盖首次失败。历史重放检查的是能否还原原始结果。
        scores = [review(DATA / (key + ".json")) for key in HOSTS]
        sys.exit(0 if scores == [3, 3, 0, 3] else 1)
    except (OSError, ValueError) as exc:
        sys.exit(f"无法复核输入文件，{exc}")
