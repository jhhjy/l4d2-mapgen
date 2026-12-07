# -*- coding: utf-8 -*-
"""r456_add_probe.py —— 给 c2 探针图注入 logic_script（r456_walk_probe）。

沿用 r450 的锚点（id 13457 的 urban_random logic_script），插在其后；
只做字节级替换，写盘后审计 CRLF/LF 与字节增量。
"""
from __future__ import annotations

import sys
from pathlib import Path


def build_block(nl: bytes, ent_id: str, script: str) -> bytes:
    """拼一个 logic_script 实体块（Tab 缩进，与 VMF 一致）。"""
    lines = [
        "entity",
        "{",
        f'\t"id" "{ent_id}"',
        '\t"classname" "logic_script"',
        '\t"origin" "0 0 1494.26"',
        f'\t"vscripts" "{script}"',
        "}",
    ]
    return nl.join(line.encode() for line in lines) + nl


def main() -> int:
    """执行注入并打印审计数字。"""
    if len(sys.argv) < 2:
        print("用法: python r456_add_probe.py <vmf> [--apply]")
        return 2
    vmf = Path(sys.argv[1])
    apply = "--apply" in sys.argv[2:]
    data = vmf.read_bytes()

    nl = b"\r\n" if b"\r\n" in data else b"\n"
    anchor = build_block(nl, "13457", "urban_random")
    new_block = build_block(nl, "20003", "r456_walk_probe")

    if data.count(anchor) != 1:
        print(f"锚点命中 {data.count(anchor)} 次（要求 1），拒绝写入")
        return 3
    if b'"r456_walk_probe"' in data:
        print("探针实体已存在，跳过")
        return 0

    out = data.replace(anchor, anchor + new_block, 1)
    print(f"原 {len(data):,} B -> 新 {len(out):,} B（Δ {len(out) - len(data):+,} B）")
    print(f"CRLF {data.count(b'\\r\\n'):,} -> {out.count(b'\\r\\n'):,}")
    if apply:
        vmf.write_bytes(out)
        print("已写入", vmf)
    else:
        print("（dry-run，加 --apply 生效）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
