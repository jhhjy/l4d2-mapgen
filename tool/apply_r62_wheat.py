# -*- coding: utf-8 -*-
"""第62轮：把麦田从「三块孤立田」扩成连片、望不到边的麦海。

做法：
1. 读三章 VMF，取现有 wheat_field_s01 静态麦丛的位置；
2. 在 256 单位网格上做多源 BFS，得到「离现有麦田的距离」；
3. 只在外扩 1~9 格（约 2300 单位）内补动态麦丛，填掉田块之间的空隙；
4. 再沿地图外圈补一圈大比例麦丛，压住地平线，制造「无边无际」；
5. 避开谷仓/建筑/主路/出生点，保留可玩路线；
6. 新实体用 prop_dynamic（solid=0），直接写进 BSP 实体块和 VMF，不重编译、不动旧光照。
"""
from __future__ import annotations

import math
import random
import shutil
from collections import deque
from pathlib import Path

import srctools.vmf as V
from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r62_bsp_backup"
NAMES = ("wheat_c1", "wheat_c2", "wheat_c3")

CELL = 256
LIMIT = 7168
N = (LIMIT * 2) // CELL
GRID_MIN = -LIMIT
Z = 522.5
MODEL = "models/props_foliage/wheat_field_s01.mdl"

# 这些材质属于建筑/谷仓，麦子不能长进墙里。
BUILDING_KEYS = ("barn", "composite", "brick", "buildings/")
# 主路保留出来，避免麦子把可走路线完全糊死；田垄/车辙可以长。
ROAD_KEYS = ("farm_road",)


def brush_bboxes(vmf: V.VMF, keys: tuple[str, ...], pad: float) -> list[tuple[float, float, float, float]]:
    """按材质筛刷体，返回外扩后的 XY 包围盒。"""
    boxes = []
    for brush in vmf.brushes:
        mats = {side.mat.lower() for side in brush.sides}
        if not any(key in mat for mat in mats for key in keys):
            continue
        pts = [pt for side in brush.sides for pt in side.planes]
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        boxes.append((min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad))
    return boxes


def inside(x: float, y: float, boxes: list[tuple[float, float, float, float]]) -> bool:
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in boxes)


def existing_wheat(vmf: V.VMF) -> list[tuple[float, float]]:
    out = []
    for ent in vmf.entities:
        if "wheat_field_s01" in str(ent.get("model", "")):
            x, y, _ = map(float, str(ent["origin"]).split())
            out.append((x, y))
    return out


def distance_grid(points: list[tuple[float, float]]) -> dict[tuple[int, int], int]:
    """多源 BFS：0=现有麦田，1..12=离麦田的格数。"""
    cells = set()
    for x, y in points:
        i = min(N - 1, max(0, int((x - GRID_MIN) // CELL)))
        j = min(N - 1, max(0, int((y - GRID_MIN) // CELL)))
        cells.add((i, j))
    dist = {cell: 0 for cell in cells}
    queue = deque(cells)
    while queue:
        i, j = queue.popleft()
        d = dist[(i, j)]
        if d >= 30:
            continue
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < N and 0 <= nj < N and (ni, nj) not in dist:
                dist[(ni, nj)] = d + 1
                queue.append((ni, nj))
    return dist


def make_entities(vmf: V.VMF, seed: int) -> list[Entity]:
    points = existing_wheat(vmf)
    dist = distance_grid(points)
    buildings = brush_bboxes(vmf, BUILDING_KEYS, 240)
    roads = brush_bboxes(vmf, ROAD_KEYS, 120)

    # 出生点、救援点、换关触发器周围留空地，避免麦子糊住关键交互。
    clear = []
    for ent in vmf.entities:
        cls = str(ent.get("classname", ""))
        if cls in ("info_player_start", "info_survivor_rescue", "trigger_changelevel") and ent.get("origin"):
            x, y, _ = map(float, str(ent["origin"]).split())
            clear.append((x, y))

    rng = random.Random(seed)
    generated: list[tuple[float, float, float, int]] = []

    # 1) 贴着现有田块外扩，填田块之间的缝；越远越稀，比例越大。
    for (i, j), d in dist.items():
        if d == 0 or d > 30:
            continue
        x = GRID_MIN + (i + 0.5) * CELL
        y = GRID_MIN + (j + 0.5) * CELL
        if abs(x) > 7000 or abs(y) > 7000:
            continue
        if inside(x, y, buildings) or inside(x, y, roads):
            continue
        if any((x - sx) ** 2 + (y - sy) ** 2 < 900 ** 2 for sx, sy in clear):
            continue

        if d <= 5:
            density = 0.30
        elif d <= 9:
            density = 0.13
        elif d <= 16:
            density = 0.055
        else:
            density = 0.025
        if rng.random() > density:
            continue

        if d <= 3:
            scale = rng.uniform(1.05, 1.40)
        elif d <= 6:
            scale = rng.uniform(1.35, 1.85)
        elif d <= 9:
            scale = rng.uniform(1.75, 2.30)
        elif d <= 16:
            scale = rng.uniform(2.20, 3.10)
        else:
            scale = rng.uniform(3.00, 4.20)
        generated.append((x + rng.uniform(-80, 80), y + rng.uniform(-80, 80), scale, d))

    # 2) 地图外圈的大比例麦丛，专压地平线；只避开建筑，不避路。
    for k in range(90):
        angle = 2.0 * math.pi * k / 90.0 + rng.uniform(-0.02, 0.02)
        radius = rng.uniform(5600, 6900)
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        if inside(x, y, buildings):
            continue
        if any((x - sx) ** 2 + (y - sy) ** 2 < 700 ** 2 for sx, sy in clear):
            continue
        generated.append((x, y, rng.uniform(3.2, 4.4), 99))

    ents = []
    for idx, (x, y, scale, _) in enumerate(generated):
        ent = Entity(vmf)
        ent["classname"] = "prop_dynamic"
        ent["model"] = MODEL
        ent["origin"] = f"{x:.2f} {y:.2f} {Z:.2f}"
        ent["angles"] = f"0 {rng.uniform(0, 360):.2f} 0"
        ent["uniformscale"] = f"{scale:.2f}"
        ent["solid"] = "0"
        ent["disableshadows"] = "1"
        ent["fademaxdist"] = "8000"
        ent["skin"] = "0"
        ent["targetname"] = f"og_r62_wheat_{idx:03d}"
        ents.append(ent)
    return ents


def main() -> int:
    BACKUP.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        vmf_path = CAMPAIGN / f"{name}.vmf"
        bsp_path = CAMPAIGN / f"{name}.bsp"
        bak_path = BACKUP / f"{name}.bsp"
        if not bak_path.exists():
            shutil.copy2(bsp_path, bak_path)

        vmf = V.VMF.parse(vmf_path)
        # 允许重复运行：先清掉上一轮 r62 的麦子。
        vmf.entities = [e for e in vmf.entities if not str(e.get("targetname", "")).startswith("og_r62_wheat_")]
        ents = make_entities(vmf, seed=6200 + NAMES.index(name) * 13)
        for ent in ents:
            vmf.entities.append(ent)
        (CAMPAIGN / f"{name}.vmf.bak-r62").write_bytes(vmf_path.read_bytes())
        vmf_path.write_text(vmf.export(inc_version=False), encoding="utf-8")

        bsp = BSP(bsp_path)
        bsp.ents.entities = [e for e in bsp.ents.entities if not str(e.get("targetname", "")).startswith("og_r62_wheat_")]
        for ent in ents:
            bsp.ents.entities.append(ent)
        bsp.save(str(bsp_path))

        print(name, "added", len(ents), "bsp", bsp_path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
