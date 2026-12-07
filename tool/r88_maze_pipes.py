# -*- coding: utf-8 -*-
"""R88：迷宫沿墙补横向管线，打断大面积金属墙的横条重复。

落点从 BSP 的 maze 地面向下取样，再在 100 单位内找朝向走廊的竖直墙面；
管线用 pipeset32d_128a，沿墙切线方向贴墙 22 单位，solid=0，不挡路。
"""
from __future__ import annotations

import json
import math
import random
import shutil
from collections import Counter
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP

from plan_round7 import point_in_face, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN = ROOT / "maps" / "campaign"
BACKUP = ROOT / "maps" / "r88_maze_before"
OUT = ROOT / "reports" / "compile_test" / "r88_maze"

NAMES = ["maze_alone", "maze_c2", "maze_c3"]
PIPE = "models/props_mill/pipeset32d_128a.mdl"
COUNT = 26


def floor_at_xy(bsp: BSP, x: float, y: float, z_start: float, z_min: float):
    best = None
    down = Vec(0, 0, -1)
    for face in bsp.faces:
        normal = face.plane.normal
        if normal.z < 0.5:
            continue
        mat = str(face.texinfo.mat)
        low = mat.lower()
        if low.startswith("tools/") or "trigger" in low or "skybox" in low or "water" in low:
            continue
        denom = normal.dot(down)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - normal.dot(Vec(x, y, z_start))) / denom
        if t <= 0:
            continue
        p = Vec(x, y, z_start) + down * t
        if not point_in_face(face, p):
            continue
        z = p.z
        if z_min < z < z_start and (best is None or z > best[0]):
            best = (z, mat)
    return best


def wall_near(bsp: BSP, x: float, y: float, z: float):
    """水平八方向找最近的竖直迷宫墙面。"""
    origin = Vec(x, y, z)
    best = None
    for ang in range(0, 360, 45):
        d = Vec(math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)
        for face in bsp.faces:
            n = face.plane.normal
            if abs(n.z) > 0.35:
                continue
            low = str(face.texinfo.mat).lower()
            if "maze_wall_metal" not in low and "maze_concrete" not in low:
                continue
            denom = n.dot(d)
            if abs(denom) < 1e-6:
                continue
            t = (face.plane.dist - n.dot(origin)) / denom
            if not (0 < t < 110):
                continue
            p = origin + d * t
            if not point_in_face(face, p):
                continue
            if best is None or t < best[0]:
                # n 可能朝墙外；翻到朝向取样点的一侧，方便向走廊偏移。
                nn = n if n.dot(origin - p) > 0 else -n
                best = (t, p, nn, low)
    return best


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    report = []
    for name in NAMES:
        vmf_path = CAMPAIGN / f"{name}.vmf"
        bsp_path = CAMPAIGN / f"{name}.bsp"
        shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
        shutil.copy2(bsp_path, BACKUP / f"{name}.bsp")

        vmf = VMF.parse(vmf_path)
        bsp = BSP(str(bsp_path))
        spawn = next(tuple(map(float, e["origin"].split())) for e in vmf.entities
                     if e["classname"] == "info_player_start")
        existing = []
        for e in vmf.entities:
            if e["classname"].casefold().startswith("prop_"):
                try:
                    existing.append(tuple(map(float, e["origin"].split())))
                except (KeyError, ValueError):
                    pass

        rng = random.Random(8820 + sum(map(ord, name)))
        candidates = []
        for gx in range(int(spawn[0] - 1500), int(spawn[0] + 1500), 96):
            for gy in range(int(spawn[1] - 1500), int(spawn[1] + 1500), 96):
                dist = math.hypot(gx - spawn[0], gy - spawn[1])
                if not (180 < dist < 1500):
                    continue
                if any(math.hypot(gx - p[0], gy - p[1]) < 120 for p in existing):
                    continue
                f = floor_at_xy(bsp, gx, gy, spawn[2] + 2400, spawn[2] - 800)
                if not f:
                    continue
                z, mat = f
                w = wall_near(bsp, gx, gy, z + 110)
                if not w:
                    continue
                t, p, n, wallmat = w
                candidates.append((p.x, p.y, z, n.x, n.y, wallmat))
        rng.shuffle(candidates)

        chosen = []
        for x, y, z, nx, ny, wallmat in candidates:
            if any(math.hypot(x - q[0], y - q[1]) < 190 for q in chosen):
                continue
            chosen.append((x, y, z, nx, ny, wallmat))
            if len(chosen) >= COUNT:
                break

        added = []
        for i, (x, y, z, nx, ny, wallmat) in enumerate(chosen):
            # 沿墙面法线往走廊偏移 22，避免半根管埋进墙里。
            ox = x + nx * 22.0
            oy = y + ny * 22.0
            # 管线模型长轴是 X，沿墙切线摆。
            tangent = (-ny, nx)
            yaw = math.degrees(math.atan2(tangent[1], tangent[0]))
            vmf.create_ent(
                "prop_dynamic",
                model=PIPE,
                origin=f"{ox:.2f} {oy:.2f} {z + 110:.2f}",
                angles=f"0 {yaw:.2f} 0",
                skin="0",
                solid="0",
                disableshadows="1",
                fadescale="1",
                fademaxdist="2500",
                targetname=f"r88_pipe_{name}_{i:02d}",
            )
            added.append({"origin": [round(ox, 2), round(oy, 2), round(z + 110, 2)],
                          "yaw": round(yaw, 2), "wall": wallmat})

        vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")
        report.append({"map": name, "spawn": list(spawn), "candidates": len(candidates),
                       "added": len(added), "pipes": added})
        print(name, "candidates", len(candidates), "pipes", len(added), flush=True)

    (OUT / "r88_maze_pipes.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT / "r88_maze_pipes.json", flush=True)


if __name__ == "__main__":
    main()
