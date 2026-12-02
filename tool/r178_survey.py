# R178 只读盘点：出生点、朝向、周边已有道具，找默认机位可见的落点
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["wheat_c1", "maze_alone", "maze_c3"]

def parse_entities(text):
    """按 entity 块粗略切分，取 classname/origin/angles/model/targetname。"""
    blocks = re.split(r'entity\s*\{', text)[1:]
    out = []
    for bl in blocks:
        fields = dict(re.findall(r'"(classname|origin|angles|model|targetname|modelscale)"\s+"([^"]*)"', bl))
        if fields:
            out.append(fields)
    return out

for name in MAPS:
    path = ROOT / "maps" / ("campaign" if name.startswith(("wheat", "metro", "skyscraper", "island")) else "") / f"{name}.vmf"
    if not path.is_file():
        print(f"{name}: MISSING {path}")
        continue
    text = path.read_text(encoding="utf-8", errors="ignore")
    ents = parse_entities(text)
    starts = [e for e in ents if e.get("classname") == "info_player_start"]
    print(f"\n=== {name} ===")
    for s in starts[:4]:
        ox, oy, oz = [float(v) for v in s.get("origin", "0 0 0").split()]
        print(f"spawn {s.get('origin')} angles {s.get('angles')}")
        # 找 350 单位内、带模型的实体，按距离排序
        near = []
        for e in ents:
            if not e.get("model") or not e.get("origin"):
                continue
            try:
                x, y, z = [float(v) for v in e["origin"].split()]
            except ValueError:
                continue
            dist = ((x - ox) ** 2 + (y - oy) ** 2 + (z - oz) ** 2) ** 0.5
            if dist < 350:
                near.append((round(dist, 1), e.get("classname"), e.get("model"), e.get("origin"), e.get("targetname", "")))
        for item in sorted(near)[:18]:
            print("  ", item)
