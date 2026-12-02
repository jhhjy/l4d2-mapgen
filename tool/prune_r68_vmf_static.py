# -*- coding: utf-8 -*-
"""第68轮：按 BSP 静态道具键裁剪 VMF 中多余的 prop_static。

比较键：模型路径、原点、角度、skin、uniformscale。
VMF 中存在但 BSP 中没有的 prop_static 会被删除，保证 VMF 重编
不会带入无效模型或 BSP 已不存在的旧道具。
"""
from __future__ import annotations

import argparse
import re
import shutil
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BACKUP = MAPS / "r68_static_prune_backup"

NAMES = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]
BACKUP.mkdir(parents=True, exist_ok=True)


def bsp_path(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def entity_spans(text: str):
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
                        yield m.start(), i + 1, text[m.start():i + 1]
                        break
            i += 1


def get_val(block: str, key: str):
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def bsp_key(p):
    s = p.scaling.x if hasattr(p.scaling, "x") else float(p.scaling)
    return (p.model, round(p.origin.x, 2), round(p.origin.y, 2), round(p.origin.z, 2),
            round(p.angles.pitch, 2), round(p.angles.yaw, 2), round(p.angles.roll, 2),
            int(p.skin), round(s, 3))


def vmf_key(block: str):
    model = get_val(block, "model")
    origin = get_val(block, "origin")
    angles = get_val(block, "angles") or "0 0 0"
    if not model or not origin:
        return None
    try:
        x, y, z = map(float, origin.split())
        p, yaw, r = map(float, angles.split())
    except Exception:
        return None
    try:
        skin = int(get_val(block, "skin") or 0)
    except Exception:
        skin = 0
    try:
        scale = float(get_val(block, "uniformscale") or 1.0)
    except Exception:
        scale = 1.0
    return (model, round(x, 2), round(y, 2), round(z, 2),
            round(p, 2), round(yaw, 2), round(r, 2), skin, round(scale, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    for name in NAMES:
        bsp = BSP(bsp_path(name))
        keys = {bsp_key(p) for p in bsp.props}
        bsp_pos = {(p.model, round(p.origin.x, 2), round(p.origin.y, 2), round(p.origin.z, 2))
                   for p in bsp.props}
        vmf_path = CAMPAIGN / f"{name}.vmf"
        text = vmf_path.read_text(encoding="utf-8", errors="ignore")
        drop = []
        drop_models = Counter()
        same_pos = 0
        no_pos = 0
        no_pos_models = Counter()
        for start, end, block in entity_spans(text):
            if get_val(block, "classname") != "prop_static":
                continue
            key = vmf_key(block)
            if key is None:
                continue
            if key not in keys:
                drop.append((start, end))
                drop_models[get_val(block, "model") or "?"] += 1
                if key[:4] in bsp_pos:
                    same_pos += 1
                else:
                    no_pos += 1
                    no_pos_models[get_val(block, "model") or "?"] += 1
        if not args.dry_run and drop:
            shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
            for start, end in reversed(drop):
                text = text[:start] + text[end:]
            vmf_path.write_text(text, encoding="utf-8")
        print(f"{name}: removed={len(drop)} bsp={len(bsp.props)} "
              f"same_pos={same_pos} no_pos={no_pos} "
              f"no_pos_models={no_pos_models.most_common(6)} models={drop_models.most_common(5)}")


if __name__ == "__main__":
    main()
