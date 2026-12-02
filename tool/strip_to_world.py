# -*- coding: utf-8 -*-
"""提取 VMF 的 header + world 块，丢弃所有 entity，用于实体泄漏地图生成 .prt。"""
import sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
lines = src.read_text(encoding="utf-8-sig", errors="replace").splitlines(keepends=True)

start = None
for i, line in enumerate(lines):
    if line.strip() == "world":
        start = i
        break
if start is None:
    raise SystemExit("找不到 world 块")

depth = 0
opened = False
end = None
for i in range(start + 1, len(lines)):
    for ch in lines[i]:
        if ch == "{":
            depth += 1
            opened = True
        elif ch == "}":
            depth -= 1
    if opened and depth == 0:
        end = i
        break
if end is None:
    raise SystemExit("world 块括号不闭合")

dst.write_text("".join(lines[: end + 1]), encoding="utf-8")
print(f"{src} -> {dst}，保留 header + world 共 {end + 1} 行")
