# -*- coding: utf-8 -*-
"""R221d：用 3 根 bridge_beam_bottom 静态道具横跨 maze_alone 主路。

梁沿 y 轴 499 长，放在 x 2160/2210/2260、y 1750、z 331，
底面 z=300，形成可看见的混凝土梁栅，不挡玩家/BOT。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
MODEL = "models/props_highway/bridge_512_botbeam.mdl"
# 三根梁的 (x, y, z)，长轴沿 X
BEAMS = [(2200, 1800, 350), (2200, 1930, 350), (2200, 2060, 350)]


def main() -> None:
    """复制一个 prop_static 块，改成三根梁后追加。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    max_id = max(int(x) for x in re.findall(r'"id" "(\d+)"', src))
    # 找第一个 prop_static 实体块
    m = re.search(r'entity\s*\{\s*"id" "\d+"[^}]*"classname" "prop_static"', src)
    if not m:
        raise RuntimeError("找不到 prop_static 实体")
    start = src.rfind("entity", 0, m.start() + 6)
    depth = 0
    end = None
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    block = src[start:end]

    chunks = []
    for x, y, z in BEAMS:
        max_id += 1
        b = re.sub(r'"id" "\d+"', f'"id" "{max_id}"', block, count=1)
        b = re.sub(r'"model" "[^"]+"', f'"model" "{MODEL}"', b)
        b = re.sub(r'"origin" "[^"]+"', f'"origin" "{x} {y} {z}"', b)
        b = re.sub(r'"angles" "[^"]+"', '"angles" "0 0 0"', b)
        chunks.append(b)
    VMF_PATH.write_text(src + "\n" + "\n".join(chunks) + "\n", encoding="utf-8")
    print(f"OK added {len(BEAMS)} beams, new ids {max_id - 2}..{max_id}")


if __name__ == "__main__":
    main()
