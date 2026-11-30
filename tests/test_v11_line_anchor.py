#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V11 行号锚定回归测试。

背景：旧版 V11 只验引文在不在文件里，uri 的 :行号 后缀被直接剥掉，
把行号改成 :999 也照样全过（案例记录 case-muse-seat-01 审查时发现，
缪斯 2026-11-30 独立复现）。本测试把语义锁住：

- 引文在所标行号处（单行 / 范围 / 缩进差异 / 单行片段）→ 不报；
- 行号挪走（越界、错行、范围平移、范围反转）→ 必须报「不在所标行号处」；
- 无行号后缀走旧口径，引文缺失仍报「不在文件中」。

自包含：夹具在临时目录现场生成。跑法：python tests/test_v11_line_anchor.py
退出码 0 = 全过，1 = 有失败。
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import verify_review_brain as V  # noqa: E402

SRC = """\
import sys

SYSTEM = (
    "prompt"
)

def main():
    payload = json.loads(r.read().decode("utf-8"))
    if args.check:
        print("ok")
    if finish == "length":
        print("[warn] truncated", file=sys.stderr)
    return payload
"""
# 行号（1 起）：3 SYSTEM=( / 8 payload=... / 9 if args.check: / 11-12 if finish...


def build_case(tmp: Path, evidence: list[dict]) -> tuple[list[dict], Path]:
    case = tmp / "case"
    (case / "artifact").mkdir(parents=True)
    data = SRC.encode("utf-8")
    (case / "artifact" / "sample.py").write_bytes(data)

    acc = hashlib.sha256()
    acc.update(b"sample.py\0")
    acc.update(data)
    acc.update(b"\0")
    manifest = {
        "root": "artifact",
        "files": [{"path": "sample.py",
                   "sha256": "sha256:" + hashlib.sha256(data).hexdigest()}],
    }
    mraw = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
    (case / "artifact.manifest.json").write_bytes(mraw)

    events = [
        {"event": "CASE_OPEN", "payload": {"artifact": {
            "manifest": {"path": "artifact.manifest.json",
                         "sha256": "sha256:" + hashlib.sha256(mraw).hexdigest()},
            "snapshot_hash": "sha256:" + acc.hexdigest(),
        }}},
        {"event": "FINDING", "payload": {"finding_id": "F-001",
                                         "evidence": evidence}},
    ]
    return events, case


def run(evidence: list[dict]) -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        events, case = build_case(Path(td), evidence)
        return V.verify_artifact(events, case)


def main() -> int:
    q_line8 = 'payload = json.loads(r.read().decode("utf-8"))'
    q_range = 'if finish == "length":\n        print("[warn] truncated", file=sys.stderr)'
    cases = [
        # (名称, evidence, 期望: None=不报 / 子串=必须报含该子串的问题)
        ("单行行号正确", [{"uri": "sample.py:8", "content": q_line8}], None),
        ("范围行号正确（多行引文）", [{"uri": "sample.py:11-12", "content": q_range}], None),
        ("缩进差异容忍（引文已去缩进）", [{"uri": "sample.py:3", "content": "SYSTEM = ("}], None),
        ("单行片段引文", [{"uri": "sample.py:9", "content": "args.check"}], None),
        ("无后缀走旧口径", [{"uri": "sample.py", "content": q_line8}], None),
        ("行号越界 :999", [{"uri": "sample.py:999", "content": q_line8}], "不在所标行号处"),
        ("行号错位 :7", [{"uri": "sample.py:7", "content": q_line8}], "不在所标行号处"),
        ("范围平移 :10-11", [{"uri": "sample.py:10-11", "content": q_range}], "不在所标行号处"),
        ("范围反转 :12-11", [{"uri": "sample.py:12-11", "content": q_range}], "不在所标行号处"),
        ("范围截断 :11-11（引文两行）", [{"uri": "sample.py:11-11", "content": q_range}], "不在所标行号处"),
        ("引文根本不在文件中", [{"uri": "sample.py:8", "content": "no_such_code()"}], "不在文件中"),
        ("清单外路径跳过", [{"uri": "other.py:8", "content": q_line8}], None),
    ]
    failed = 0
    for name, evidence, expect in cases:
        problems = run(evidence)
        if expect is None:
            ok = not problems
            detail = f"problems={problems}"
        else:
            ok = any(expect in p for p in problems)
            detail = f"expect {expect!r} in {problems}"
        print(f"{'✅' if ok else '❌'} {name}" + ("" if ok else f" — {detail}"))
        failed += 0 if ok else 1
    print(f"\n{len(cases) - failed}/{len(cases)} 通过")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
