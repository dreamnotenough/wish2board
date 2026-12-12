#!/usr/bin/env python3
"""通过 Trae 的 CDP 端口，用不同模型跑同一句愿望，产出 cases/trae/<模型>.json。

用法：python tools/trae_multimodel.py [--models "GLM-5.4:glm-5.4,MiniMax-M3:minimax-m3"]
前置：Trae 已用 --remote-debugging-port=9223 启动、已登录、工作区=本仓库根。
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cases" / "trae"
LOG = ROOT / "cases" / "trae" / "run-log.json"

PROMPT = """你是一个硬件需求解析器。请只做一件事：把需求解析成 JSON 契约，不要改任何代码、不要运行构建。

1) 读 cases/A/wish.md
2) 读 agent/library.py 里 BLOCKS 的键名与 verify 状态（只允许用 verify 为 proven 的块）
3) 读 agent/contract.py 顶部的 FIELDS 与 validate()（这是字段白名单，多一个字段都不行）

输出一个 JSON 对象，字段严格限定为：
  name(字符串) / summary(字符串) / blocks(字符串数组) / frequency_hz(数字) /
  max_size_mm([宽,高] 数字数组) / budget_cny(数字) / layers(整数) / lock(字符串数组)

然后把这个 JSON 原样写入文件 cases/trae/__FILE__.json（只写 JSON，不要加注释、不要加代码围栏）。
最后在对话里回复：模型名称、你写的文件路径、以及你对 blocks 的选择理由（一句话）。"""

TRIGGER = "span.icd-model-select-trigger-value-name"
INPUT = "div.chat-input-v2-input-box-editable[contenteditable='true']"


def wait_file(p: Path, timeout: float = 240.0) -> float:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if p.exists() and p.stat().st_size > 20:
            time.sleep(1.5)  # 等写完
            return time.time() - t0
        time.sleep(1.0)
    return -1.0


def last_reply(page) -> str:
    try:
        txt = page.evaluate(
            """() => {
              const nodes=[...document.querySelectorAll('[class*="chat-message"], [class*="markdown"], .chat-input-v2-input-box-editable')];
              const blocks=[...document.querySelectorAll('div')].filter(d=>d.className && /chat-.*(content|text|bubble)/i.test(d.className));
              const last = blocks[blocks.length-1];
              return last ? (last.innerText||'').slice(0,4000) : '';
            }"""
        )
        return txt or ""
    except Exception:
        return ""


def main() -> int:
    from playwright.sync_api import sync_playwright

    models = [
        ("Doubao-Seed-2.1-Pro", "doubao-seed-2.1-pro", "solo_agent_1__Doubao-Seed-2.1-Pro"),
        ("Qwen3.8-Max", "qwen3.8-max", "solo_agent_1__qwen3.8-max"),
        ("MiniMax-M3", "minimax-m3", "solo_agent_1__minimax-m3"),
        ("Kimi-K3", "kimi-k3", "solo_agent_1__kimi-k3"),
        ("GLM-5.3", "glm-5.3", "solo_agent_1__glm-5.3"),
    ]
    if "--models" in sys.argv:
        raw = sys.argv[sys.argv.index("--models") + 1]
        models = [tuple(x.split(":", 2)) for x in raw.split(",")]

    OUT.mkdir(parents=True, exist_ok=True)
    log = json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []

    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
        page = b.contexts[0].pages[0]
        for label, fname, opt in models:
            target = OUT / f"{fname}.json"
            if target.exists():
                target.unlink()
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)

            # 新任务
            try:
                page.get_by_text("新任务", exact=False).first.click()
                page.wait_for_timeout(1200)
            except Exception as e:
                print("newtask skip:", e, flush=True)

            # 选模型
            page.locator(TRIGGER).first.click()
            page.wait_for_timeout(500)
            item = page.locator(f'[data-option-value="{opt}"]')
            item.first.scroll_into_view_if_needed()
            item.first.click()
            page.wait_for_timeout(600)
            got = page.locator(TRIGGER).first.inner_text().strip()
            print(f"[{fname}] model -> {got}", flush=True)
            if got != label:
                log.append({"model": label, "file": fname, "error": f"selector={got}"})
                continue

            # 输入并发送
            t0 = time.time()
            box = page.locator(INPUT).first
            box.click()
            page.keyboard.insert_text(PROMPT.replace("__FILE__", fname))
            page.wait_for_timeout(400)
            page.keyboard.press("Enter")
            secs = wait_file(target)
            elapsed = round(time.time() - t0, 1)

            entry = {"model": label, "file": fname, "elapsed_s": elapsed,
                     "written": target.exists(), "reply": last_reply(page)[:1500]}
            if target.exists():
                try:
                    entry["content"] = json.loads(target.read_text(encoding="utf-8"))
                except Exception as e:
                    entry["parse_error"] = str(e)
            log.append(entry)
            LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"[{fname}] written={target.exists()} elapsed={elapsed}s", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
