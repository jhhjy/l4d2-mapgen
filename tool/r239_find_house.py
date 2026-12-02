# -*- coding: utf-8 -*-
"""R239：定位 wheat_c1 疑似悬空农舍的实体与模型来源。"""
from __future__ import annotations

import re
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.vmf")
TEXT = VMF.read_text(encoding="utf-8", errors="ignore")


def entity_blocks(text: str):
    """按花括号深度提取 entity 块，避免被内部嵌套块截断。"""
    for m in re.finditer(r"(?m)^[ \t]*entity[ \t]*\n[ \t]*\{", text):
        brace = text.find("{", m.start(), m.end())
        depth = 0
        i = brace
        in_string = False
        while i < len(text):
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != "\\"):
                in_string = not in_string
            elif not in_string:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        yield text[m.start():i + 1]
                        break
            i += 1


def val(block: str, key: str) -> str:
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def xyz(s: str):
    """解析 origin；空字符串也会被 split 成空元组，必须显式判长度。"""
    try:
        vals = tuple(float(v) for v in s.split())
        return vals if len(vals) == 3 else None
    except Exception:
        return None


rows = []
for block in entity_blocks(TEXT):
    cls = val(block, "classname")
    origin = xyz(val(block, "origin"))
    if origin is None:
        continue
    x, y, z = origin
    # 农舍大致在 -3250..-3095 / -2550..-2129，机位在 -2500,-2500；扩大检索半径避免漏边界。
    if -3800 <= x <= -2600 and -3100 <= y <= -1800 and 300 <= z <= 1000:
        model = val(block, "model")
        rows.append((z, x, y, cls, model, val(block, "angles"), val(block, "hammerid")))

rows.sort()
print(f"命中 {len(rows)} 个实体（按 z 升序）")
for z, x, y, cls, model, angles, hammerid in rows:
    print(f"z={z:.1f} x={x:.1f} y={y:.1f} {cls} model={model or '-'} angles={angles or '-'} hammer={hammerid or '-'}")

# 进一步列出这栋农舍附近所有静态道具，便于判断是整栋模型还是一组部件。
print("\n附近 prop_static：")
for block in entity_blocks(TEXT):
    if val(block, "classname") != "prop_static":
        continue
    origin = xyz(val(block, "origin"))
    if origin is None:
        continue
    x, y, z = origin
    if -3500 <= x <= -2800 and -2800 <= y <= -1900 and 400 <= z <= 900:
        print(f"  x={x:.1f} y={y:.1f} z={z:.1f} model={val(block, 'model')} skin={val(block, 'skin') or '-'}")
