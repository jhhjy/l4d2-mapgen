# -*- coding: utf-8 -*-
"""列出地铁三图目标附近 900 单位内的道具实体，辅助判断遮挡物。"""
from __future__ import annotations
import re, sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign")
TARGETS = {
    "metro_c1": (-1530, -1060, -670),
    "metro_c2": (-2500, 360, -670),
    "metro_c3": (-2480, 450, -665),
}
for name, (tx, ty, tz) in TARGETS.items():
    text = (ROOT / f"{name}.vmf").read_text(encoding="utf-8", errors="ignore")
    ents = re.findall(r"entity\s*\{([\s\S]*?)\n\}", text)
    rows = []
    for e in ents:
        model = re.search(r'"model"\s+"([^"]+)"', e)
        origin = re.search(r'"origin"\s+"([\d.\-]+) ([\d.\-]+) ([\d.\-]+)"', e)
        cls = re.search(r'"classname"\s+"([^"]+)"', e)
        target = re.search(r'"targetname"\s+"([^"]+)"', e)
        if not (model and origin):
            continue
        x, y, z = map(float, origin.groups())
        d = ((x - tx) ** 2 + (y - ty) ** 2 + (z - tz) ** 2) ** 0.5
        if d <= 900:
            rows.append((d, cls.group(1) if cls else "?", target.group(1) if target else "-", model.group(1), x, y, z))
    rows.sort()
    print(f"\n== {name} near ({tx},{ty},{tz}) ==")
    for r in rows[:24]:
        print(f"{r[0]:7.1f} {r[1]:20s} {r[2]:22s} {r[3]:55s} {r[4]:9.1f} {r[5]:9.1f} {r[6]:8.1f}")
