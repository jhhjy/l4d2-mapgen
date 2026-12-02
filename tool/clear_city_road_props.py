# 清理新路走廊里的杂草/灌木 prop，避免“草从沥青里长出来”。
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"

# 与 build_city_color_road_sample.py 保持一致的 5 条路走廊（略收 10 单位，避免误删路缘外的装饰）。
ROADS = [
    (-3180, -2820, -4500, -800),  # 竖 x=-3000
    (-680, -320, -450, 2600),     # 竖 x=-500
    (1820, 2180, 900, 4600),      # 竖 x=2000
    (-4000, -1500, -3180, -2820), # 横 y=-3000
    (-550, 4600, 2320, 2680),     # 横 y=2500
]

VEG = ("grass", "fern", "bush", "plant", "weed", "shrub", "tree")


def entity_blocks(text: str):
    """按大括号配对切 entity，返回 (start,end,block) 列表。"""
    starts = [m.start() for m in re.finditer(r"^entity\s*\r?\n\{", text, re.M)]
    blocks = []
    for s in starts:
        brace = text.find("{", s)
        depth = 1
        i = brace + 1
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        blocks.append((s, i, text[s:i]))
    return blocks


def in_road(x: float, y: float) -> bool:
    for x0, x1, y0, y1 in ROADS:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def main() -> None:
    text = VMF.read_text(errors="ignore")
    blocks = entity_blocks(text)
    removed = 0
    kept = 0
    for s, e, block in blocks:
        cls = re.search(r'"classname"\s*"([^"]+)"', block)
        if not cls or cls.group(1) not in ("prop_static", "prop_physics", "prop_dynamic"):
            continue
        model = re.search(r'"model"\s*"([^"]+)"', block)
        origin = re.search(r'"origin"\s*"([^"]+)"', block)
        if not model or not origin:
            continue
        if not any(v in model.group(1).lower() for v in VEG):
            continue
        try:
            x, y, _z = map(float, origin.group(1).split())
        except ValueError:
            continue
        if in_road(x, y):
            removed += 1
        else:
            kept += 1

    if not removed:
        print("no vegetation props on roads")
        return

    # 从后往前删，避免偏移。
    for s, e, block in reversed(blocks):
        cls = re.search(r'"classname"\s*"([^"]+)"', block)
        model = re.search(r'"model"\s*"([^"]+)"', block)
        origin = re.search(r'"origin"\s*"([^"]+)"', block)
        if not cls or not model or not origin:
            continue
        if cls.group(1) not in ("prop_static", "prop_physics", "prop_dynamic"):
            continue
        if not any(v in model.group(1).lower() for v in VEG):
            continue
        try:
            x, y, _z = map(float, origin.group(1).split())
        except ValueError:
            continue
        if in_road(x, y):
            text = text[:s] + text[e:]

    VMF.write_text(text)
    print(f"removed vegetation props on roads: {removed}, kept elsewhere: {kept}")


if __name__ == "__main__":
    main()
