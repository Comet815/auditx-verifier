#!/usr/bin/env python3
"""本地模型当“工具人”：给骨架 + 说明，让它填实现。

不走 subagent（子代理启动 prompt 4 万+ token，本地窗口吃不下），
直接打 llama.cpp 的 /v1/chat/completions，上下文只有你给的东西。

用法：
  # 骨架 + 任务说明
  python local_worker.py --task "补全 TODO，只输出函数体" --skeleton a.py --out a.filled.py
  # 说明走 stdin
  echo "把 for 循环改成列表推导" | python local_worker.py --stdin --skeleton a.py
  # 纯问答/短生成
  python local_worker.py --task "写一个 3 行的 powershell 函数：列出最近 5 个 .log"

依赖：llama.cpp 在 http://127.0.0.1:8080 起着（D:\\llama.cpp\\start.cmd）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "http://127.0.0.1:8080/v1"
DEFAULT_MODEL = "local"

SYSTEM = (
    "You are a precise coding assistant. "
    "Output ONLY code: no markdown fences, no explanations, no examples. "
    "Keep the skeleton's order, names and indentation. Fill every TODO."
)


def strip_fences(text: str) -> str:
    """模型爱自带 ``` 围栏，去掉它们，只留代码。"""
    t = text.strip()
    m = re.fullmatch(r"```[a-zA-Z0-9_+-]*\n(.*?)\n?```", t, re.S)
    if m:
        return m.group(1).strip("\n")
    # 只有开围栏的情况
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = re.sub(r"\n?```\s*$", "", t)
    return t.strip("\n")


def build_prompt(task: str, skeleton: str | None, lang: str | None) -> str:
    parts = []
    if lang:
        parts.append(f"Language: {lang}")
    parts.append("TASK:\n" + task.strip())
    if skeleton:
        parts.append(
            "SKELETON (fill in, output the complete code):\n"
            + skeleton.rstrip()
        )
    else:
        parts.append("Output the code now.")
    return "\n\n".join(parts)


def call(base: str, model: str, messages: list[dict], *, max_tokens: int,
         temperature: float, timeout: float, seed: int | None = None) -> dict:
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    if seed is not None:
        body["seed"] = seed
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"llama.cpp HTTP {e.code}: {detail}")
    except urllib.error.URLError as e:
        raise SystemExit(
            f"连不上 llama.cpp（{base}）：{e.reason}\n先跑 D:\\llama.cpp\\start.cmd"
        )
    payload["_elapsed"] = time.time() - started
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", help="任务说明")
    ap.add_argument("--stdin", action="store_true", help="任务说明从 stdin 读")
    ap.add_argument("--skeleton", help="骨架文件路径（可选）")
    ap.add_argument("--lang", help="语言提示，如 python / powershell / ts")
    ap.add_argument("--system", default=SYSTEM)
    ap.add_argument("--out", help="结果写到文件；缺省打到 stdout")
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-tokens", type=int, default=1536)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--keep-fences", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="写文件后做语法自检（python: ast.parse）")
    args = ap.parse_args()

    task = args.task or ""
    if args.stdin or not task:
        task = sys.stdin.read()
    if not task.strip():
        ap.error("没有任务说明：给 --task 或 --stdin")

    skeleton = None
    if args.skeleton:
        try:
            skeleton = open(args.skeleton, encoding="utf-8").read()
        except OSError as e:
            raise SystemExit(f"读骨架失败：{e}")

    messages = [
        {"role": "system", "content": args.system},
        {"role": "user", "content": build_prompt(task, skeleton, args.lang)},
    ]
    payload = call(
        args.base, args.model, messages,
        max_tokens=args.max_tokens, temperature=args.temperature,
        timeout=args.timeout, seed=args.seed,
    )

    choice = (payload.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    finish = choice.get("finish_reason")
    usage = payload.get("usage") or {}
    elapsed = payload.get("_elapsed", 0)

    if not text.strip():
        print(
            f"[warn] 输出为空 finish_reason={finish} usage={usage}",
            file=sys.stderr,
        )
        return 2
    if finish == "length":
        print("[warn] 撞到 max_tokens 被截断，调大 --max-tokens", file=sys.stderr)

    code = text if args.keep_fences else strip_fences(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(code + "\n")
        print(
            f"[ok] {args.out}  {len(code)} chars  {elapsed:.1f}s  "
            f"in={usage.get('prompt_tokens')} out={usage.get('completion_tokens')}",
            file=sys.stderr,
        )
        if args.check:
            if (args.lang or "").lower().lstrip(".") in ("python", "py", ""):
                import ast
                try:
                    ast.parse(code)
                    print("[check] python 语法通过", file=sys.stderr)
                except SyntaxError as e:
                    print(f"[check] 语法错误 行{e.lineno}: {e.msg}", file=sys.stderr)
                    return 3
            else:
                print(f"[check] 暂不支持 {args.lang} 的自检，跳过", file=sys.stderr)
    else:
        sys.stdout.write(code + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
