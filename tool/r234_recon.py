# -*- coding: utf-8 -*-
"""R234 只读侦察：maze_c2 出生区光照/净空 与 island_c1 撤离区近旁实体。

不写 BSP/VMF，只输出候选事实，供本轮选图和落点。
"""
from __future__ import annotations

import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from plan_round7 import BSP, existing_props, find_floor, solid_at  # noqa: E402
from r174_bsp_near import parse_blocks  # noqa: E402

MAPS = {
    "maze_c2": ROOT / "maps" / "maze_c2.bsp",
    "island_c1": ROOT / "maps" / "campaign" / "island_c1.bsp",
}


def read_ents(path: Path) -> str:
    """读 BSP 的 LUMP_ENTITIES。"""
    data = path.read_bytes()
    off, length = struct.unpack_from("<ii", data, 12)
    return data[off:off + length].decode("utf-8", "replace")


def vec(text: str):
    """把 origin/angles 转三元组。"""
    try:
        return tuple(float(v) for v in text.replace(",", " ").split()[:3])
    except ValueError:
        return None


def blocks(text: str, token: str):
    """按花括号配对提取实体块。"""
    for m in re.finditer(token + r"\s*\{", text):
        depth = 0
        for i in range(m.end() - 1, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    yield text[m.start():i + 1]
                    break


def field(block, key: str) -> str:
    """读实体键值；兼容 r174 的 dict 解析结果。"""
    if isinstance(block, dict):
        return block.get(key, "")
    m = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', block)
    return m.group(1) if m else ""


def main() -> None:
    """逐图打印出生点和近旁事实。"""
    for name, path in MAPS.items():
        print(f"\n===== {name} =====")
        data = path.read_bytes()
        bsp = BSP(path)
        ents = parse_blocks(read_ents(path))
        classes = Counter(field(e, "classname") for e in ents)
        spawns = [e for e in ents if field(e, "classname") == "info_player_start"]
        print("classes", classes.most_common(12))
        print("spawn_count", len(spawns))
        if not spawns:
            continue
        sp = spawns[0]
        pos = vec(field(sp, "origin"))
        ang = vec(field(sp, "angles"))
        print("spawn", pos, "angles", ang)
        eye_z = pos[2] + 50 if pos else None

        # 视线前方 0/80/160/240 单位抬头净空
        yaw = ang[1] if ang else 0
        for dist in (0, 80, 160, 240):
            x = pos[0] + dist * math.cos(math.radians(yaw))
            y = pos[1] + dist * math.sin(math.radians(yaw))
            floor = find_floor(bsp, x, y, pos[2] + 200, pos[2])
            ceil = None
            for dz in range(16, 400, 4):
                if solid_at(bsp, x, y, pos[2] + dz):
                    ceil = pos[2] + dz
                    break
            print(f"  fwd={dist:3d} ({x:.1f},{y:.1f}) floor={floor} ceiling_first_solid={ceil}")

        # 近旁灯光
        lights = []
        for e in ents:
            if field(e, "classname") not in ("light", "light_spot", "light_dynamic", "env_projectedtexture"):
                continue
            lp = vec(field(e, "origin"))
            if lp is None:
                continue
            d = math.dist(lp, pos)
            if d <= 900:
                lights.append((round(d, 1), field(e, "classname"), field(e, "targetname"), lp,
                                field(e, "_light"), field(e, "brightness"), field(e, "distance")))
        lights.sort()
        print("lights_near_900", len(lights))
        for r in lights[:15]:
            print("  L", r)

        # 近旁道具，按距离
        props = existing_props(path)
        near = []
        for px, py, pz, model, cls in props:
            d = math.dist((px, py, pz), pos)
            if d <= 700:
                near.append((round(d, 1), round(px, 2), round(py, 2), round(pz, 2), model, cls))
        near.sort()
        print("props_near_700", len(near))
        for r in near[:20]:
            print("  P", r)


if __name__ == "__main__":
    main()
