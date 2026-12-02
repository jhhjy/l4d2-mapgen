# -*- coding: utf-8 -*-
"""R281 步骤一：只读打印待改 brush 的 VMF 原文块。

目的：改坐标前先看清 plane 行的确切写法、id 行与块边界，
为后续"字节级替换"准备精确的定位锚点。只读，不写任何文件。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
TARGETS = ["6173", "5791", "5917", "5910", "5903", "6064", "5952"]
OUT = ROOT / "reports" / "r281_vmf_before_blocks.txt"


def split_blocks(text: str):
    """按行扫描，返回 [(起始行号, 行列表)]，块以 'solid' 开头、'}' 结束。"""
    lines = text.splitlines(keepends=True)
    blocks = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == "solid":
            start = i
            depth = 0
            while i < len(lines):
                depth += lines[i].count("{") - lines[i].count("}")
                if depth == 0 and i > start:
                    i += 1
                    break
                i += 1
            blocks.append((start, lines[start:i]))
        else:
            i += 1
    return blocks


def block_id(block_lines):
    """从块内读取 "id" "NNNN"。"""
    for line in block_lines:
        s = line.strip()
        if s.startswith('"id"'):
            parts = s.split('"')
            if len(parts) >= 4:
                return parts[3]
    return None


def main() -> int:
    """打印目标 brush 的完整原文，并写一份到 reports 供比对。"""
    text = VMF_PATH.read_text(encoding="utf-8", errors="surrogateescape")
    blocks = split_blocks(text)
    print("total_solid_blocks", len(blocks))
    found = {}
    for start, lines in blocks:
        bid = block_id(lines)
        if bid in TARGETS:
            found[bid] = (start + 1, lines)

    chunks = []
    for bid in TARGETS:
        if bid not in found:
            print("MISSING", bid)
            continue
        lineno, lines = found[bid]
        header = f"===== solid id={bid} start_line={lineno} lines={len(lines)} ====="
        print(header)
        body = "".join(lines)
        print(body)
        chunks.append(header + "\n" + body + "\n")
    OUT.write_text("".join(chunks), encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
