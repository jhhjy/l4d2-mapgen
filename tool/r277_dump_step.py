# -*- coding: utf-8 -*-
"""R277：打印 maze_c3 西台北侧台阶之一（bbox y1420..1436）的原始 solid 文本。

只读；用于核对台阶是“台阶”还是“楔形坡”，以及各面材质。
"""
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_c3.vmf")
t = VMF.read_bytes().decode("utf-8").replace("\r\n", "\n")

needle = '(1696 1420 0)'
i = t.find(needle)
print("needle_index", i)
while i != -1:
    s = t.rfind("solid", 0, i)
    # 向前找到 solid 块起点（含缩进）
    print("=" * 60)
    print(t[s - 20 : s + 1600])
    i = t.find(needle, i + 1)
    if i > 400000:
        break
