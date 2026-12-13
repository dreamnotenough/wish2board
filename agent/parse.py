"""许愿解析：一句话 → wish.json（契约）。

只做一件事——把自然语言翻成白名单字段，翻不动就报错让人补，不猜。
模型返回不合规时，把校验错误原样回传给它重试一次（第二次仍不合格就失败），
这样「解析成功率」是可测的，不是玄学。
"""

from __future__ import annotations

import json
from typing import Any

import llm
from library import describe
from contract import normalize, validate, loads_strict

SYSTEM = """你是 WishBoard 的需求解析器，只输出 JSON，不要任何解释。

把用户的一句话硬件需求，翻译成下面这份契约（字段名必须完全一致）：

{
  "name": "项目名（中文，8 字以内）",
  "summary": "一句话复述你要做的东西",
  "blocks": ["功能块 id", "..."],
  "outputs": [{"id": "LED1", "kind": "led", "behavior": "breathing"}],
  "frequency_hz": 1.0,
  "max_size_mm": [60, 40],
  "budget_cny": 20,
  "layers": 2,
  "lock": [],
  "changes": []
}

功能块只能从下面这些 id 里选（选不出就照实写你最接近的判断，不要编新 id）：
%s

规则：
1. 必须把用户需求完整覆盖到 blocks 里；不要漏块，也不要为凑数加块。
2. behavior 只能是 breathing / blink / steady。
3. frequency_hz 是闪烁/呼吸频率，用户没说就写 1.0。
4. max_size_mm 用户没说就写 [60, 40]；budget_cny 没说写 20；layers 没说写 2。
5. lock 是「不要动」的东西，只允许 board_outline / mount_holes / pin_mapping / part_placement；
   用户说「板框不能动」就写 ["board_outline"]。
6. changes 只在用户说「在上一次的基础上改」时才填，格式二选一：
   {"op": "set", "target": "C5", "field": "value", "value": "10uF"}
   {"op": "add_part", "id": "TP1", "symbol": "TEST_POINT", "footprint": "TP0.5", "value": "TP",
    "pins": {"1": "OUT"}, "pcb_place": [1110, 320, 0], "sch_place": [980, 425, 0]}
7. 不许出现上面没列出的字段。只输出一个 JSON 对象。""" % describe()

EXAMPLES = [
    ("做一块锂电池供电、Type-C 充电的 555 呼吸灯板，板子别太大，成本控制在 15 元以内",
     '{"name":"许愿呼吸灯","summary":"锂电池供电、Type-C 充电的 555 呼吸灯板",'
     '"blocks":["usb-c-sink","li-charger","timer-555","led-driver"],'
     '"outputs":[{"id":"LED1","kind":"led","behavior":"breathing"}],'
     '"frequency_hz":1.0,"max_size_mm":[60,40],"budget_cny":15,"layers":2,"lock":[],"changes":[]}'),
    ("在上一次的基础上改：呼吸频率降到 0.5Hz，再在定时器输出上加一个测试点，板和安装孔不许动。",
     '{"name":"许愿呼吸灯-改版","summary":"0.5Hz 呼吸 + OUT 测试点，板框不动",'
     '"blocks":["usb-c-sink","li-charger","timer-555","led-driver","test-point"],'
     '"outputs":[{"id":"LED1","kind":"led","behavior":"breathing"}],'
     '"frequency_hz":0.5,"max_size_mm":[60,40],"budget_cny":15,"layers":2,'
     '"lock":["board_outline"],'
     '"changes":[{"op":"set","target":"C5","field":"value","value":"10uF"},'
     '{"op":"add_part","id":"TP1","symbol":"TEST_POINT","footprint":"TP0.5","value":"TP",'
     '"pins":{"1":"OUT"},"pcb_place":[1110,320,0],"sch_place":[980,425,0]}]}'),
]


def parse(wish: str, model: str, retries: int = 1) -> dict[str, Any]:
    """返回 {contract, trace}；解析失败抛 RuntimeError（带最后一次错误细节）。"""
    messages = [{"role": "system", "content": SYSTEM}]
    for user, assistant in EXAMPLES:
        messages.append({"role": "user", "content": user})
        messages.append({"role": "assistant", "content": assistant})
    messages.append({"role": "user", "content": wish})

    trace: list[dict] = []
    errors: list[str] = []
    for attempt in range(retries + 1):
        if model.startswith("ollama:"):
            from matrix_local import chat
            r = chat(model.removeprefix("ollama:"),messages)
            r["usage"] = {"total_tokens": (r.get("prompt_tokens") or 0)+(r.get("completion_tokens") or 0)}
        else:
            r = llm.chat(model, messages, max_tokens=1200)
        trace.append({"attempt": attempt + 1, "latency_s": r["latency_s"],
                      "tokens": (r.get("usage") or {}).get("total_tokens"),
                      "chars": len(r["text"] or "")})
        try:
            obj = loads_strict(r["text"] or "")
            errors = validate(obj)
            if not errors:
                trace[-1]["ok"] = True
                return {"contract": normalize(obj), "trace": trace, "model": model}
        except (ValueError, json.JSONDecodeError) as exc:
            errors = [f"输出不是合法 JSON：{exc}"]
        trace[-1]["ok"] = False
        trace[-1]["errors"] = errors
        messages.append({"role": "assistant", "content": r["text"] or ""})
        messages.append({"role": "user",
                         "content": "上面的输出不合格：" + "；".join(errors) +
                                    "。请修正后只输出一个合法 JSON 对象。"})
    raise RuntimeError("解析失败：" + "；".join(errors))


if __name__ == "__main__":
    import sys
    text = sys.argv[1]
    got = parse(text, "Qwen3.8-Flash (0.52x)")
    print(json.dumps(got, ensure_ascii=False, indent=2))
