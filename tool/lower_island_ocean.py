# -*- coding: utf-8 -*-
"""精准降低海岛 func_water_analog 顶面：只改法线朝上的那块 side 的 plane，
保留侧面在 z=8 的端点，避免 brush 退化。
用法：python lower_island_ocean.py [--apply] [--map island_c1]
"""
import re
import sys
from pathlib import Path

WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["island_c1", "island_c2", "island_c3"]
APPLY = "--apply" in sys.argv
ONLY = None
if "--map" in sys.argv:
    ONLY = sys.argv[sys.argv.index("--map") + 1]
    MAPS = [ONLY]

def find_entity(text: str, classname: str) -> tuple[int, int] | None:
    """找包含目标 classname 的 entity 起止。"""
    pos = text.find(f'"classname" "{classname}"')
    if pos < 0:
        return None
    start = text.rfind("entity", 0, pos)
    i = text.find("{", start)
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return start, j + 1
    return None

for name in MAPS:
    path = WS / f"maps/campaign/{name}.vmf"
    text = path.read_text(encoding="utf-8", errors="ignore")
    span = find_entity(text, "func_water_analog")
    if not span:
        print(f"{name}: 没有 func_water_analog")
        continue
    start, end = span
    block = text[start:end]
    # 逐个 side 找 plane，算叉积法线
    changed = 0
    for m in re.finditer(r'side\s*\{', block):
        ss = m.end() - 1
        depth = 0
        for se in range(ss, len(block)):
            if block[se] == "{":
                depth += 1
            elif block[se] == "}":
                depth -= 1
                if depth == 0:
                    side = block[ss:se + 1]
                    pm = re.search(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', side)
                    if not pm:
                        continue
                    p = [float(v) for v in pm.groups()]
                    a = (p[3] - p[0], p[4] - p[1], p[5] - p[2])
                    b = (p[6] - p[0], p[7] - p[1], p[8] - p[2])
                    nz = a[0] * b[1] - a[1] * b[0]
                    zs = (p[2], p[5], p[8])
                    # 顶面：法线沿 z、三点 z 同为 8
                    if abs(nz) > 0.8 and all(abs(z - 8.0) < 0.01 for z in zs):
                        new_plane = (f'"plane" "({p[0]:g} {p[1]:g} -2) '
                                     f'({p[3]:g} {p[4]:g} -2) '
                                     f'({p[6]:g} {p[7]:g} -2)"')
                        block = block.replace(pm.group(0), new_plane, 1)
                        changed += 1
                    break
    if changed:
        text = text[:start] + block + text[end:]
        print(f"{name}: 顶面 8 -> -2，side 数 {changed}")
        if APPLY:
            path.write_text(text, encoding="utf-8", newline="")
            print("  已写回")
    else:
        print(f"{name}: 没找到可改的顶面")
print("apply=", APPLY)
