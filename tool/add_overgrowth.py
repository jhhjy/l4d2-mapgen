# -*- coding: utf-8 -*-
"""给 15 张成品图注入杂草/枯草实体（BSP entity lump，不重编地图）。

策略：
- 城市/海岛/麦田：在现有植被、路灯、消防栓、栅栏、干草堆等落点周围铺
  杂草块（weed_patch01）和单丛（weed_clump01），模拟 28 年后被植被吞没的地面；
- 地铁：只沿既有花坛/岩石/zombie spawn 撒单丛，避免室内出现大片草地；
- 迷宫：按 route.json 的开阔格子撒单丛，贴地且不挡路。

所有杂草实体 solid=0，不参与碰撞和 NAV，只增加视觉密度。
"""
from __future__ import annotations

import argparse
import json
import random
import re
import struct
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps" / "campaign"
CITY = {"skyscraper_c1", "skyscraper_c2", "skyscraper_c3"}
METRO = {"metro_c1", "metro_c2", "metro_c3"}
MAZE = {"maze_alone", "maze_c2", "maze_c3"}
ISLAND = {"island_c1", "island_c2", "island_c3"}
WHEAT = {"wheat_c1", "wheat_c2", "wheat_c3"}
ALL_MAPS = sorted(CITY | METRO | MAZE | ISLAND | WHEAT)

FOLIAGE_RE = re.compile(
    r"props_foliage|props_urban/planter|props_street/(firehydrant|newspaper|trashbin)|"
    r"props_downtown/street_lamp|props_junk/(gascan|barrel)|"
    r"props_fairgrounds|props_fortifications", re.I
)
CITY_PROP_RE = re.compile(r"props_urban/garbage_can|props_street|props_downtown", re.I)
WHEAT_PROP_RE = re.compile(r"wood_fence|haybail|swamp_rock|mall_tree|urban_bush|telephone_pole", re.I)
METRO_PROP_RE = re.compile(r"swamp_rock|planter|mall_bush|mall_fern|urban_bush|mall_grass", re.I)


def parse_entities(path: Path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.findall(r"entity\s*\{(.*?)\n\}", text, re.S)
    out = []
    for b in blocks:
        def get(k):
            m = re.search(r'"' + k + r'"\s+"([^"]*)"', b)
            return m.group(1) if m else ""
        out.append({
            "classname": get("classname"),
            "model": get("model"),
            "origin": get("origin"),
            "targetname": get("targetname"),
            "angles": get("angles"),
        })
    return out


def get_anchors(m: str):
    """返回 [(x,y,z,kind)]，kind=patch/single。"""
    anchors = []
    ents = parse_entities(MAPS / f"{m}.vmf")
    for e in ents:
        o = e["origin"]
        if not o:
            continue
        try:
            x, y, z = map(float, o.split())
        except ValueError:
            continue
        model = e["model"].lower()
        cname = e["classname"]
        if m in CITY:
            if FOLIAGE_RE.search(model) and "wheat_field" not in model and "weed_" not in model:
                anchors.append((x, y, z, "patch"))
            elif CITY_PROP_RE.search(model):
                anchors.append((x, y, z, "patch"))
            elif cname == "info_zombie_spawn":
                anchors.append((x, y, z, "spawn"))
        elif m in ISLAND:
            if FOLIAGE_RE.search(model) and "wheat_field" not in model and "weed_" not in model:
                anchors.append((x, y, z, "patch"))
            elif cname == "info_zombie_spawn":
                anchors.append((x, y, z, "spawn"))
        elif m in WHEAT:
            if WHEAT_PROP_RE.search(model) and "wheat_field" not in model:
                anchors.append((x, y, z, "single"))
        elif m in METRO:
            if METRO_PROP_RE.search(model):
                anchors.append((x, y, z, "single"))
            elif cname == "info_zombie_spawn":
                anchors.append((x, y, z, "spawn"))
            elif cname == "info_player_start":
                anchors.append((x, y, z, "playerstart"))
    return anchors


def maze_cells(m: str):
    p = ROOT / "maps" / f"{m}.route.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    grid = data["grid"]; n = int(grid["N"]); cell = float(grid["CELL"])
    x0 = float(grid.get("X0", 0)); y0 = float(grid.get("Y0", 0))
    nodes = set()
    for a, b in data["cells"]["edges"]:
        nodes.add(int(a)); nodes.add(int(b))
    cells = []
    for idx in sorted(nodes):
        i, j = idx % n, idx // n
        cells.append((x0 + (i + 0.5) * cell, y0 + (j + 0.5) * cell, 0.0, "single"))
    return cells


def build_entities(m: str, seed: int = 20261126):
    rnd = random.Random(seed + sum(map(ord, m)))
    ents = []
    anchors = get_anchors(m)
    if m in MAZE:
        anchors = maze_cells(m)
        for e in parse_entities(MAPS / f"{m}.vmf"):
            if e["classname"] == "info_player_start" and e["origin"]:
                try:
                    x, y, z = map(float, e["origin"].split())
                except ValueError:
                    continue
                anchors.append((x, y, z, "playerstart"))

    if m in CITY:
        spawns = [a for a in anchors if a[3] == "spawn"]
        patch_anchors = [a for a in anchors if a[3] != "spawn"]
        # 第49轮：参考视频里街面被草吞没，旧版每 6 个锚点才 1 块草皮太稀。
        # 改成每 4 个锚点 1 块草皮、每个锚点至少 1 丛，隔一个再加 1 丛；
        # 僵尸出生点每个都铺草皮，并给 4 丛，覆盖玩家实际走的路线。
        for i, (x, y, z, kind) in enumerate(patch_anchors):
            if i % 4 == 0:
                ents.append(make_ent("patch", x + rnd.uniform(-42, 42), y + rnd.uniform(-42, 42), z,
                                     rnd.uniform(0.78, 1.12)))
            ents.append(make_ent("single", x + rnd.uniform(-95, 95), y + rnd.uniform(-95, 95), z,
                                 rnd.uniform(0.72, 1.24)))
            if i % 2 == 0:
                ents.append(make_ent("single", x + rnd.uniform(-110, 110), y + rnd.uniform(-110, 110), z,
                                     rnd.uniform(0.68, 1.20)))
        # 僵尸出生点沿实际路线分布，是城市里最可靠的地面落点；沿路线补草皮和单丛
        for i, (x, y, z, kind) in enumerate(spawns):
            ents.append(make_ent("patch", x + rnd.uniform(-65, 65), y + rnd.uniform(-65, 65), z,
                                 rnd.uniform(0.72, 1.02)))
            for k in range(4):
                ents.append(make_ent("single", x + rnd.uniform(-125, 125), y + rnd.uniform(-125, 125), z,
                                     rnd.uniform(0.68, 1.28)))
    elif m in ISLAND:
        spawns = [a for a in anchors if a[3] == "spawn"]
        # 海岛上一轮只有 347 个，路边看起来还是稀。这里提高草皮比例，
        # 每个锚点至少 1 丛，隔一个再补 1 丛；出生点也铺草皮。
        for i, (x, y, z, kind) in enumerate([a for a in anchors if a[3] != "spawn"]):
            if i % 3 == 0:
                ents.append(make_ent("patch", x + rnd.uniform(-36, 36), y + rnd.uniform(-36, 36), z,
                                     rnd.uniform(0.65, 0.95)))
            ents.append(make_ent("single", x + rnd.uniform(-85, 85), y + rnd.uniform(-85, 85), z,
                                 rnd.uniform(0.55, 0.95)))
            if i % 2 == 0:
                ents.append(make_ent("single", x + rnd.uniform(-105, 105), y + rnd.uniform(-105, 105), z,
                                     rnd.uniform(0.52, 0.90)))
        for i, (x, y, z, kind) in enumerate(spawns):
            ents.append(make_ent("patch", x + rnd.uniform(-55, 55), y + rnd.uniform(-55, 55), z,
                                 rnd.uniform(0.62, 0.92)))
            for k in range(3):
                ents.append(make_ent("single", x + rnd.uniform(-100, 100), y + rnd.uniform(-100, 100), z,
                                     rnd.uniform(0.55, 0.95)))
    elif m in WHEAT:
        # 麦田内部已经密植，这里只在栅栏/干草堆/岩石/树边补杂草，避免田里穿帮
        for i, (x, y, z, kind) in enumerate(anchors):
            if i % 2 == 0:
                continue
            ents.append(make_ent("single", x + rnd.uniform(-45, 45), y + rnd.uniform(-45, 45), z,
                                 rnd.uniform(0.38, 0.70)))
    elif m in METRO:
        # 地铁室内只撒单丛，规模小，贴着花坛/岩石/出生点；出生点额外补一圈，
        # 保证玩家一落地就能看见植被，而不是只有远处一小撮。
        for x, y, z, kind in anchors:
            if kind == "playerstart":
                for k in range(5):
                    ents.append(make_ent("single", x + rnd.uniform(-80, 80), y + rnd.uniform(-80, 80), z,
                                         rnd.uniform(0.28, 0.50)))
            else:
                ents.append(make_ent("single", x + rnd.uniform(-38, 38), y + rnd.uniform(-38, 38), z,
                                     rnd.uniform(0.28, 0.52)))
    elif m in MAZE:
        # 开阔格子每 2 格 1 丛，偏移到格子角落，避免正中间挡视线；
        # 出生点额外撒一圈，保证 maze 的开场也有可见植被。
        for i, (x, y, z, kind) in enumerate(anchors):
            if kind == "playerstart":
                for k in range(10):
                    ents.append(make_ent("single", x + rnd.uniform(-140, 140), y + rnd.uniform(-140, 140), z,
                                         rnd.uniform(0.28, 0.48)))
            elif i % 2 == 0:
                ents.append(make_ent("single", x + rnd.uniform(-70, 70), y + rnd.uniform(-70, 70), z,
                                     rnd.uniform(0.26, 0.46)))
    return ents


def make_ent(kind: str, x: float, y: float, z: float, scale: float):
    model = "models/props_foliage/weed_patch01.mdl" if kind == "patch" else "models/props_foliage/weed_clump01.mdl"
    yaw = random.Random(int(x * 7 + y * 13 + z)).uniform(0, 360)
    return {
        "classname": "prop_dynamic",
        "model": model,
        "origin": f"{x:.1f} {y:.1f} {z:.1f}",
        "angles": f"0 {yaw:.1f} 0",
        "modelscale": f"{scale:.2f}",
        "solid": "0",
        "fademaxdist": "3500",
        "skin": "0",
    }


def ent_text(e: dict, idx: int, mapname: str):
    lines = ["{", f'"id" "{90000 + idx}"']
    for k, v in e.items():
        lines.append(f'"{k}" "{v}"')
    lines.append(f'"targetname" "og_weed_{mapname}_{idx:04d}"')
    lines.append("}")
    return "\n".join(lines)


def strip_old_weeds(text: str) -> str:
    """只保留非杂草实体；重复运行不会把旧草叠成两份。"""
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                block = text[start:i + 1]
                if '"targetname" "og_weed_' not in block:
                    out.append(block)
                start = None
    return "\n".join(out)


def inject_bsp(path: Path, blocks: list[str]):
    raw = path.read_bytes()
    off, length, version, fourcc = struct.unpack_from("<iiii", raw, 12)
    old = raw[off:off + length].rstrip(b"\x00")
    try:
        old_text = old.decode("utf-8")
    except UnicodeDecodeError:
        old_text = old.decode("utf-8", "ignore")
    old_text = strip_old_weeds(old_text)
    clean = (old_text + "\n" + "\n".join(blocks) + "\n").encode("utf-8") + b"\x00"
    new_off = len(raw)
    out = bytearray(raw)
    out.extend(clean)
    struct.pack_into("<iiii", out, 12, new_off, len(clean), version, fourcc)
    return bytes(out), len(blocks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    targets = [args.map] if args.map else ALL_MAPS
    for m in targets:
        ents = build_entities(m)
        if args.limit:
            ents = ents[:args.limit]
        blocks = [ent_text(e, i, m) for i, e in enumerate(ents)]
        print(f"{m}: {len(ents)} weeds ({sum(1 for e in ents if 'patch' in e['model'])} patches, "
              f"{sum(1 for e in ents if 'clump' in e['model'])} clumps)")
        if args.dry_run:
            continue
        bsp = MAPS / f"{m}.bsp"
        if not bsp.exists():
            bsp = ROOT / "maps" / f"{m}.bsp"
        if not bsp.exists():
            print("  MISSING BSP", bsp); continue
        bak = bsp.with_suffix(".bsp.bak-overgrowth-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(bsp, bak)
        data, n = inject_bsp(bsp, blocks)
        bsp.write_bytes(data)
        print(f"  OK {bsp.name}: +{n} ents, {len(data)} bytes, backup {bak.name}")


if __name__ == "__main__":
    main()
