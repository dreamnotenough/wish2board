"""最小 OpenAI 兼容客户端：从 DSH 凭据文件读 key，绝不落盘到仓库。"""
import json, os, re, time, urllib.request

CRED = os.environ.get("DSH_CREDENTIALS", r"D:/DeepSeekHarness/dsh-home/.credentials.yaml")
BASE = os.environ.get("WISHBOARD_BASE_URL", "https://open-ai.baomiao.cn/v1")

def api_key():
    v = os.environ.get("BAOMIAO_API_KEY")
    if v: return v.strip()
    txt = open(CRED, encoding="utf-8").read()
    m = re.search(r"^\s*BAOMIAO_API_KEY:\s*(\S+)\s*$", txt, re.M)
    if not m: raise SystemExit("BAOMIAO_API_KEY not found (set env or .credentials.yaml)")
    return m.group(1).strip().strip('"')

def chat(model, messages, temperature=0.0, timeout=180, max_tokens=2000):
    body = json.dumps({"model": model, "messages": messages, "temperature": temperature,
                       "max_tokens": max_tokens}).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key()})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"HTTP {e.code} {e.reason}: {body}") from None
    dt = time.time() - t0
    msg = data["choices"][0]["message"]
    msg = msg.get("content") if isinstance(msg, dict) else msg
    if not msg and isinstance(data["choices"][0]["message"], dict):
        msg = data["choices"][0]["message"].get("reasoning_content") or ""
    if not msg:
        raise RuntimeError("empty content: " + json.dumps(data, ensure_ascii=False)[:300])
    usage = data.get("usage") or {}
    return {"text": msg, "latency_s": round(dt, 2), "model": data.get("model", model),
            "usage": usage}
