# -*- coding: utf-8 -*-
"""沿麦田真实轮廓生成外圈枯草带（prop_dynamic，不重编译 BSP）。

思路：
1. 每块麦田模型按 444×376 的覆盖面积在 40u 网格上打格；
2. 求所有麦田块的并集，找出四邻缺格的边界格；
3. 每个边界格沿缺失方向的外法线往外撒一丛 weed_clump01，带随机缩放/朝向；
4. 按 110u 间距抽稀，避免一圈过密。

用法：
  python tool/add_edge_weeds.py --dry-run wheat_c1
  python tool/add_edge_weeds.py wheat_c1 wheat_c2 wheat_c3
"""
from __future__ import annotations

import argparse
import math
import random
import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import Entity

ROOT = Path(__file__).resolve().parent.parent
CELL = 40.0
HALF_X = 222.0
HALF_Y = 188.0
MIN_SPACING = 240.0
MODEL = "models/props_foliage/weed_patch01.mdl"


def footprint_cells(bsp: BSP) -> tuple[set[tuple[int, int]], float]:
    """把所有麦田块覆盖的格子并起来，返回 (格子集合, 地面 z)。"""
    cells: set[tuple[int, int]] = set()
    zs: list[float] = []
    for prop in bsp.props:
        if "wheat_field_s01" not in str(prop.model):
            continue
        o = prop.origin
        zs.append(o.z)
        gx0 = math.floor((o.x - HALF_X) / CELL)
        gx1 = math.floor((o.x + HALF_X) / CELL)
        gy0 = math.floor((o.y - HALF_Y) / CELL)
        gy1 = math.floor((o.y + HALF_Y) / CELL)
        for gx in range(gx0, gx1 + 1):
            for gy in range(gy0, gy1 + 1):
                cells.add((gx, gy))
    if not zs:
        raise RuntimeError("没有找到麦田 prop")
    return cells, sum(zs) / len(zs)


def boundary_cells(cells: set[tuple[int, int]]) -> list[tuple[int, int]]:
    """四邻缺格即为边界格；内部格不出现在结果里。"""
    out = []
    for gx, gy in cells:
        if ((gx + 1, gy) not in cells or (gx - 1, gy) not in cells
                or (gx, gy + 1) not in cells or (gx, gy - 1) not in cells):
            out.append((gx, gy))
    return out


def pick_sparse(cells: list[tuple[int, int]], seed: int) -> list[tuple[int, int]]:
    """随机抽稀，保持边界上约 110u 一丛。"""
    rnd = random.Random(seed)
    shuffled = cells[:]
    rnd.shuffle(shuffled)
    picked: list[tuple[int, int]] = []
    for gx, gy in shuffled:
        x, y = (gx + 0.5) * CELL, (gy + 0.5) * CELL
        if all((x - (p[0] + 0.5) * CELL) ** 2 + (y - (p[1] + 0.5) * CELL) ** 2
               >= MIN_SPACING ** 2 for p in picked):
            picked.append((gx, gy))
    return picked


def outward(gx: int, gy: int, cells: set[tuple[int, int]]) -> tuple[float, float] | None:
    """边界格外法线；两向都缺就是角点斜向外。"""
    nx = ny = 0.0
    if (gx + 1, gy) not in cells:
        nx += 1
    if (gx - 1, gy) not in cells:
        nx -= 1
    if (gx, gy + 1) not in cells:
        ny += 1
    if (gx, gy - 1) not in cells:
        ny -= 1
    if nx == 0 and ny == 0:
        return None
    n = math.hypot(nx, ny)
    return nx / n, ny / n


def add_one(name: str, dry: bool) -> None:
    path = ROOT / "maps" / f"{name}.bsp"
    if not path.exists():
        path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    bsp = BSP(path)
    existing = sum(1 for e in bsp.ents.entities
                   if str(e.get("targetname", "")).startswith("og_weed_edge_"))
    if existing:
        print(f"{name}: 已有 {existing} 个边缘草，跳过（避免重复叠加）")
        return

    cells, z = footprint_cells(bsp)
    boundary = boundary_cells(cells)
    picked = pick_sparse(boundary, seed=5700 + sum(ord(c) for c in name))
    if dry:
        print(f"{name}: footprint={len(cells)} boundary={len(boundary)} picked={len(picked)} z={z:.1f}")
        return

    vmf = bsp.ents
    ids = [int(e["id"]) for e in vmf.entities if str(e["id"]).isdigit()]
    base = max(ids) + 10 if ids else 9000
    rnd = random.Random(5700 + sum(ord(c) for c in name))
    added = 0
    for i, (gx, gy) in enumerate(picked):
        d = outward(gx, gy, cells)
        if d is None:
            continue
        nx, ny = d
        # 边界格中心 + 半个格外偏 + 20u，避开麦穗根部
        px = (gx + 0.5) * CELL + nx * (CELL * 1.2 + 60) + rnd.uniform(-14, 14)
        py = (gy + 0.5) * CELL + ny * (CELL * 1.2 + 60) + rnd.uniform(-14, 14)
        target = f"og_weed_edge_{name}_{i:04d}"
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i),
            "classname": "prop_dynamic",
            "targetname": target,
            "model": MODEL,
            "origin": f"{px:.1f} {py:.1f} {z:.1f}",
            "angles": f"0 {rnd.uniform(0, 360):.1f} 0",
            "modelscale": f"{rnd.uniform(0.50, 0.72):.2f}",
            "solid": "0",
            "skin": "0",
            "fademaxdist": "1800",
        }))
        added += 1

    bak = path.with_suffix(".bsp.bak-r57-edgeweed")
    if not bak.exists():
        shutil.copy2(path, bak)
    bsp.save(path)
    print(f"{name}: footprint={len(cells)} boundary={len(boundary)} added={added} "
          f"z={z:.1f} -> {path.name} {path.stat().st_size} B, backup {bak.name}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("maps", nargs="+")
    args = ap.parse_args()
    for name in args.maps:
        add_one(name, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
