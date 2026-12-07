# -*- coding: utf-8 -*-
"""r450_add_probe.py —— 向 wheat c2 切洞版 VMF 注入电梯测试 logic_script。

规则：
  * 只做字节级插入，不整文件回写文本模式（协议第 9 条）。
  * 插入点选在现有 logic_script（urban_random）块之后，保持实体区结构。
  * 换行风格按源文件实测（本图是纯 LF），插入后再次审计 CRLF / LF 计数与字节增量。

用法：
  python tool/r450_add_probe.py <vmf> [--apply]
不带 --apply 只打印将要插入的内容与增量。
"""
from __future__ import annotations

import sys
from pathlib import Path


def build_block(nl: bytes, ent_id: str, script: str) -> bytes:
    """按给定换行符拼一个 logic_script 实体块（缩进用 Tab，与 VMF 一致）。"""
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
    """执行注入并输出审计数字。"""
    if len(sys.argv) < 2:
        print("用法: python r450_add_probe.py <vmf> [--apply]")
        return 2
    vmf = Path(sys.argv[1])
    apply = "--apply" in sys.argv[2:]
    data = vmf.read_bytes()

    nl = b"\r\n" if b"\r\n" in data else b"\n"
    anchor = build_block(nl, "13457", "urban_random")
    new_block = build_block(nl, "20001", "r450_elev_probe")

    if data.count(anchor) != 1:
        print(f"锚点命中 {data.count(anchor)} 次（要求 1），拒绝写入")
        return 3
    if b'"id" "20001"' in data:
        print("id 20001 已存在，拒绝重复注入")
        return 3
    if b'"r450_elev_probe"' in data:
        print("探针实体已存在，无需注入")
        return 0

    out = data.replace(anchor, anchor + new_block, 1)
    delta = len(out) - len(data)
    crlf_before = data.count(b"\r\n")
    lf_before = data.count(b"\n") - crlf_before
    crlf_after = out.count(b"\r\n")
    lf_after = out.count(b"\n") - crlf_after
    print(f"换行={('CRLF' if nl == b'\\r\\n' else 'LF')}  原 {len(data):,} B -> 新 {len(out):,} B（Δ {delta:+,} B）")
    print(f"CRLF {crlf_before:,} -> {crlf_after:,}；纯 LF {lf_before:,} -> {lf_after:,}")

    if apply:
        vmf.write_bytes(out)
        print(f"已写入 {vmf}")
    else:
        print("（dry-run，未写入；加 --apply 生效）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
