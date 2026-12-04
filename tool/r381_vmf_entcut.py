# -*- coding: utf-8 -*-
"""R381：从 VMF 里按 classname 剪掉指定实体块（只做试验变体，不改定版）。

为什么要有它：本轮六关重编后实机装载卡死在 `Host_NewGame` 之后、
`env_cubemap ... ignoring` 那一行，连不带 NAV 也卡；而备份的 R379 版 BSP
能正常进图。差异只有实体表（+672 B）。要定位是 checkpoint 门还是 logic_auto
引起，就现场剪出变体各自编一次：剪门 / 剪 logic_auto，谁不卡就是谁。

用法：
  python tool\\r381_vmf_entcut.py <in.vmf> <out.vmf> <classname 关键字>
说明：按「entity 行 → 花括号配平」整块删除，大小写不敏感。
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    """逐块扫描 entity 段，命中关键字的整块丢弃。"""
    if len(sys.argv) < 4:
        print("用法：python tool\\r381_vmf_entcut.py <in.vmf> <out.vmf> <类名关键字>")
        return 2
    src, dst, needle = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].lower()
    lines = src.read_text(encoding="utf-8", errors="ignore").splitlines(keepends=True)

    out: list[str] = []
    i = 0
    cut = 0
    while i < len(lines):
        if lines[i].strip() == "entity":
            # 找到该 entity 块的起止（花括号配平）
            start = i
            j = i + 1
            # 跳过 "entity" 后可能单独成行的 "{"
            while j < len(lines) and lines[j].strip() != "{":
                j += 1
            depth = 0
            while j < len(lines):
                s = lines[j].strip()
                depth += s.count("{") - s.count("}")
                j += 1
                if depth == 0:
                    break
            block = "".join(lines[start:j])
            if needle in block.lower():
                cut += 1
                i = j
                continue
            out.append(block)
            i = j
            continue
        out.append(lines[i])
        i += 1

    dst.write_text("".join(out), encoding="utf-8")
    print(f"剪掉 {cut} 个 classname 含 {needle!r} 的实体块，写出 {dst.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
