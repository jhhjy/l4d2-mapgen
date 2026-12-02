# -*- coding: utf-8 -*-
"""从 nav_save_selected 全量导出里提取 area 283。"""
import re
from pathlib import Path

P = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r258_nav_export_all.txt")
text = P.read_text(encoding="utf-8", errors="ignore")


def brace_end(s: str, ob: int) -> int:
    """括号配对，忽略引号内。"""
    depth = 0; q = False; esc = False
    for i in range(ob, len(s)):
        c = s[i]
        if q:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': q = False
            continue
        if c == '"': q = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: return i + 1
    raise ValueError

m = re.search(r'\n\t"283"\n\t\{', text)
if not m:
    raise SystemExit("找不到 area 283")
ob = text.index("{", m.start())
e = brace_end(text, ob)
block = text[m.start():e]
print(block)
