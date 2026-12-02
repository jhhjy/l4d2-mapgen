# -*- coding: utf-8 -*-
"""R276：打印 maze_alone.vmf 中模板 solid 的原始文本，供字节级插入参考。

用法：python tool/r276_show_solid.py 5805
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_alone.vmf"


def main() -> int:
    """按 solid id 打印完整 solid 文本块。"""
    target = sys.argv[1] if len(sys.argv) > 1 else "5805"
    text = VMF.read_bytes().decode("utf-8", errors="replace")
    needle = '"id" "' + target + '"'
    i = text.find(needle)
    if i < 0:
        print("NOT_FOUND", target)
        return 1
    start = text.rfind("solid", 0, i)
    end = text.find("editor", i)
    if end < 0:
        end = i + 2000
    print(text[start:end])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
