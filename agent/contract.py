"""WishBoard 契约层：把一句愿望固化成可验收的 wish.json。

设计原则（对应 README 的「契约先行，规则判定」）：
- 字段少，但每一条都是硬约束，缺了就判不可解；
- 只接受白名单字段，模型多写一个字段也算不合格（防幻觉扩散）；
- 解析失败要能指出是哪个字段、错在哪，便于把错误回传给模型重试。
"""

from __future__ import annotations

import json
import math
from typing import Any

# 允许出现的字段；类型用于粗校验，细校验在 validate() 里
FIELDS: dict[str, tuple[type, ...]] = {
    "name": (str,),
    "summary": (str,),
    "blocks": (list,),
    "outputs": (list,),
    "frequency_hz": (int, float),
    "max_size_mm": (list,),
    "budget_cny": (int, float),
    "layers": (int,),
    "lock": (list,),
    "changes": (list,),
}

REQUIRED = ("name", "blocks")

CHANGE_OPS = {"set", "add_part"}


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate(obj: Any) -> list[str]:
    """返回错误列表；空列表代表合格。"""
    errs: list[str] = []
    if not isinstance(obj, dict):
        return [f"顶层必须是对象，收到 {type(obj).__name__}"]

    unknown = [k for k in obj if k not in FIELDS]
    if unknown:
        errs.append(f"不认识的字段：{', '.join(unknown)}（只允许 {', '.join(FIELDS)}）")

    for key in REQUIRED:
        if key not in obj:
            errs.append(f"缺少必填字段 {key}")

    for key, value in obj.items():
        if key not in FIELDS:
            continue
        if key in ("frequency_hz", "budget_cny"):
            if not _is_num(value):
                errs.append(f"{key} 必须是有限数值")
            continue
        if key == "layers" and isinstance(value, int) and not isinstance(value, bool):
            continue
        if not isinstance(value, FIELDS[key]):
            errs.append(f"{key} 类型应为 {FIELDS[key][0].__name__}，收到 {type(value).__name__}")

    blocks = obj.get("blocks")
    if isinstance(blocks, list):
        if not blocks:
            errs.append("blocks 不能为空：至少声明一个功能块")
        bad = [b for b in blocks if not isinstance(b, str) or not b]
        if bad:
            errs.append(f"blocks 里的元素必须是非空字符串：{bad}")
        elif len(set(blocks)) != len(blocks):
            errs.append("blocks 有重复项")

    outs = obj.get("outputs")
    if isinstance(outs, list):
        for i, o in enumerate(outs):
            if not isinstance(o, dict):
                errs.append(f"outputs[{i}] 必须是对象")
                continue
            if not o.get("id"):
                errs.append(f"outputs[{i}] 缺少 id")
            if o.get("behavior") not in (None, "breathing", "blink", "steady"):
                errs.append(f"outputs[{i}].behavior 只能是 breathing/blink/steady")

    size = obj.get("max_size_mm")
    if isinstance(size, list):
        if len(size) != 2 or not all(_is_num(x) for x in size):
            errs.append("max_size_mm 必须是 [宽mm, 高mm] 两个数字")
        elif min(size) <= 0:
            errs.append("max_size_mm 必须为正数")

    if "frequency_hz" in obj and _is_num(obj["frequency_hz"]) and obj["frequency_hz"] <= 0:
        errs.append("frequency_hz 必须为正数")
    if "budget_cny" in obj and _is_num(obj["budget_cny"]) and obj["budget_cny"] <= 0:
        errs.append("budget_cny 必须为正数")
    if "layers" in obj and isinstance(obj["layers"], int) and obj["layers"] not in (2, 4, 6):
        errs.append("layers 只支持 2 / 4 / 6（平台只允许偶数层）")

    lock = obj.get("lock")
    if isinstance(lock, list):
        allowed_lock = {"board_outline", "mount_holes", "pin_mapping", "part_placement"}
        bad_lock = [x for x in lock if not isinstance(x,str) or x not in allowed_lock]
        if bad_lock:
            errs.append(f"lock 只支持 {sorted(allowed_lock)}，收到 {bad_lock}")

    changes = obj.get("changes")
    if isinstance(changes, list):
        for i, c in enumerate(changes):
            errs.extend(_validate_change(i, c))

    return errs


def _validate_change(i: int, c: Any) -> list[str]:
    errs: list[str] = []
    if not isinstance(c, dict):
        return [f"changes[{i}] 必须是对象"]
    op = c.get("op")
    if not isinstance(op,str) or op not in CHANGE_OPS:
        return [f"changes[{i}].op 只能是 {'/'.join(sorted(CHANGE_OPS))}"]
    if op == "set":
        if not c.get("target"):
            errs.append(f"changes[{i}] set 需要 target")
        if c.get("field") not in ("value", "footprint"):
            errs.append(f"changes[{i}].field 只能是 value / footprint")
        if not isinstance(c.get("value"), str) or not c.get("value"):
            errs.append(f"changes[{i}].value 必须是非空字符串")
    else:  # add_part
        for key in ("id", "symbol", "footprint", "value"):
            if not c.get(key):
                errs.append(f"changes[{i}] add_part 需要 {key}")
        pins = c.get("pins")
        if not isinstance(pins, dict) or not pins:
            errs.append(f"changes[{i}].pins 必须是 {{引脚: 网络}}")
        for key in ("pcb_place", "sch_place"):
            v = c.get(key)
            if v is not None and (not isinstance(v, list) or len(v) != 3):
                errs.append(f"changes[{i}].{key} 必须是 [x, y, 旋转角]")
    return errs


def normalize(obj: dict) -> dict:
    """补齐默认值，得到后续阶段的规范契约。"""
    out = dict(obj)
    out.setdefault("summary", "")
    out.setdefault("outputs", [])
    out.setdefault("frequency_hz", 1.0)
    out.setdefault("budget_cny", 30)
    out.setdefault("layers", 2)
    out.setdefault("lock", [])
    out.setdefault("changes", [])
    if "max_size_mm" not in out:
        out["max_size_mm"] = [60.0, 40.0]
    return out


def loads_strict(text: str) -> Any:
    """从模型输出里取 JSON：容忍 ```json 围栏与前后废话，但不猜内容。"""
    s = text.strip()
    if s.startswith("```"):
        lines = [ln for ln in s.splitlines() if not ln.strip().startswith("```")]
        s = "\n".join(lines).strip()
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("输出里没有 JSON 对象")
    return json.loads(s[start : end + 1])
