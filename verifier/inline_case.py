#!/usr/bin/env python3
"""inline_case.py — 把案例包的数据内联进 verifier/shell.html，生成可双击的 verify.html

背景：examples/ 下的 case-*/verify.html 是「双击即验」的单文件页面，
数据（账本 / 公钥 / 清单）以 JSON 内联在 <script id="bundled"> 里。
以前这一步是手工做的，案例一重发就没人记得怎么重出——现在固定成脚本。

用法：
    python verifier/inline_case.py examples/case-demo
    python verifier/inline_case.py <案例目录> [--out <输出路径>] [--case-id <名字>]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

SHELL = Path(__file__).resolve().with_name("shell.html")
CORE = Path(__file__).resolve().with_name("verifier_core.js")


def build(case: Path, case_id: str) -> str:
    bundled = {
        "caseId": case_id,
        "ledgerText": (case / "findings.jsonl").read_text(encoding="utf-8"),
        "pubkeyPem": (case / "pubkey.pem").read_text(encoding="utf-8"),
        "manifestText": (case / "artifact.manifest.json").read_text(encoding="utf-8"),
    }
    # 内联进 <script> 前把 "</" 转义，避免账本里出现 </script> 时提前收尾。
    payload = json.dumps(bundled, ensure_ascii=False).replace("</", "<\\/")
    html = SHELL.read_text(encoding="utf-8")
    html = html.replace("/*__CORE__*/", CORE.read_text(encoding="utf-8"))
    html = html.replace("__TITLE__", f"{case_id} · 审查庭离线验证")
    return html.replace("__BUNDLED__", payload)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="生成内联了案例数据的 verify.html")
    ap.add_argument("case", help="案例目录（含 findings.jsonl / pubkey.pem / artifact.manifest.json）")
    ap.add_argument("--out", default=None, help="输出路径（默认 <案例目录>/verify.html）")
    ap.add_argument("--case-id", default=None, help="内联的 caseId（默认取目录名）")
    args = ap.parse_args(argv)

    case = Path(args.case)
    out = Path(args.out) if args.out else case / "verify.html"
    out.write_text(build(case, args.case_id or case.name), encoding="utf-8")
    print(f"已生成：{out}（{out.stat().st_size / 1024:.1f} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
