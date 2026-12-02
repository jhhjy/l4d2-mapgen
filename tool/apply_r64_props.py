# -*- coding: utf-8 -*-
"""第64轮第二批：给室外图补静态植被，给室内图补蕨类/碎石。

静态 prop 不占 edict、不参与碰撞，只增加画面层次。所有落点避开玩家出生点
260 单位，避免再次糊脸。写入 BSP 的 static prop lump。
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from pathlib import Path

from srctools.bsp import BSP, StaticProp, StaticPropFlags
from srctools.math import Angle, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
MAPS = ROOT / "maps"

CITY = {"skyscraper_c1", "skyscraper_c2", "skyscraper_c3"}
METRO = {"metro_c1", "metro_c2", "metro_c3"}
MAZE = {"maze_alone", "maze_c2", "maze_c3"}
ISLAND = {"island_c1", "island_c2", "island_c3"}
WHEAT = {"wheat_c1", "wheat_c2", "wheat_c3"}
TARGETS = CITY | ISLAND | METRO | MAZE

FOLIAGE = re.compile(r"props_foliage/(urban|mall)_(bush|fern|grass|palm|tree|bigplant|big_plant|bigleaves|plant)", re.I)
ROCK = re.compile(r"props_foliage/swamp_rock", re.I)


def src(name: str) -> Path:
    p = CAMPAIGN / f"{name}.bsp"
    return p if p.exists() else MAPS / f"{name}.bsp"


def parse_vmf_entities(name: str):
    path = CAMPAIGN / f"{name}.vmf"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="ignore")
    out = []
    for block in re.findall(r"entity\s*\{(.*?)\n\}", text, re.S):
        def get(k):
            m = re.search(r'"' + k + r'"\s+"([^"]*)"', block)
            return m.group(1) if m else ""
        model = get("model")
        origin = get("origin")
        if not model or not origin or not FOLIAGE.search(model):
            continue
        try:
            x, y, z = map(float, origin.split())
        except ValueError:
            continue
        out.append((x, y, z, model))
    return out


def player_start(name: str):
    path = CAMPAIGN / f"{name}.vmf"
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="ignore")
    for block in re.findall(r"entity\s*\{(.*?)\n\}", text, re.S):
        if '"classname" "info_player_start"' not in block:
            continue
        m = re.search(r'"origin"\s+"([^"]*)"', block)
        if m:
            try:
                return tuple(map(float, m.group(1).split()))
            except ValueError:
                return None
    return None


def leaves_at(bsp, x, y, z):
    return {
        leaf for leaf in bsp.visleafs
        if leaf.mins.x <= x <= leaf.maxes.x
        and leaf.mins.y <= y <= leaf.maxes.y
        and leaf.mins.z <= z <= leaf.maxes.z
    }


def add_prop(bsp, props, model, x, y, z, yaw, tag):
    if not (-16000 < x < 16000 and -16000 < y < 16000):
        return False
    vis = leaves_at(bsp, x, y, z)
    if not vis:
        return False
    props.append(StaticProp(
        model, Vec(x, y, z), Angle(0, yaw, 0), Vec(1, 1, 1), vis,
        0, StaticPropFlags.NO_SHADOW, 0, 0.0, 0.0, Vec(255, 255, 255), 1.0,
        0, 0, 0, 0, 0, 0, Vec(255, 255, 255), 255, False, 32, 32,
    ))
    return True


def route_cells(name: str):
    p = MAPS / f"{name}.route.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    g = data["grid"]
    n, cell = int(g["N"]), float(g["CELL"])
    x0, y0 = float(g.get("X0", 0)), float(g.get("Y0", 0))
    nodes = set()
    for a, b in data["cells"]["edges"]:
        nodes.add(int(a)); nodes.add(int(b))
    cells = []
    for idx in sorted(nodes):
        i, j = idx % n, idx // n
        cells.append((x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell))
    return cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    names = [args.only] if args.only else sorted(TARGETS)
    for name in names:
        if name not in TARGETS:
            raise SystemExit(f"unsupported map {name}")
        bsp = BSP(src(name))
        props = bsp.props
        anchors = parse_vmf_entities(name)
        spawn = player_start(name)
        rng = random.Random(6400 + sum(map(ord, name)))
        added = 0
        if name in CITY:
            models = ["models/props_foliage/urban_bush01.mdl",
                      "models/props_foliage/urban_fern01.mdl",
                      "models/props_foliage/weed_patch01.mdl"]
            max_add = 450
        elif name in ISLAND:
            models = ["models/props_foliage/urban_bush01.mdl",
                      "models/props_foliage/urban_fern01.mdl",
                      "models/props_foliage/weed_patch01.mdl"]
            max_add = 500
        elif name in METRO:
            models = ["models/props_foliage/mall_fern01.mdl",
                      "models/props_foliage/mall_bush01.mdl",
                      "models/props/debris/floor_rubble1.mdl"]
            max_add = 200
        else:
            models = ["models/props/debris/floor_rubble1.mdl",
                      "models/props_foliage/weed_clump01.mdl"]
            max_add = 260

        cand = []
        if name in MAZE:
            for x, y in route_cells(name):
                cand.append((x, y, 32.0))
        else:
            for x, y, z, _ in anchors:
                for _ in range(2):
                    a = rng.uniform(0, math.tau)
                    r = rng.uniform(60, 150)
                    cand.append((x + math.cos(a) * r, y + math.sin(a) * r, z))

        for x, y, z in cand:
            if added >= max_add:
                break
            if spawn and math.hypot(x - spawn[0], y - spawn[1]) < 450:
                continue
            # 墙面花盆/高台的锚点会把草送到天花板；只保留接近出生点地面高度的落点
            if spawn and abs(z - spawn[2]) > 120:
                continue
            # 和现有静态 prop 保持距离，避免重叠
            if any(math.hypot(x - p.origin.x, y - p.origin.y) < 70 for p in props
                   if "weed_" in p.model or "urban_" in p.model or "mall_" in p.model):
                continue
            model = models[added % len(models)]
            if add_prop(bsp, props, model, x, y, z, rng.uniform(0, 360), f"og_r64_{name}"):
                added += 1
        if not args.dry_run:
            bsp.save()
        print(f"{name}: +{added} static props, total={len(props)}, anchors={len(anchors)}")


if __name__ == "__main__":
    main()
