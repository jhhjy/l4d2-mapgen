# -*- coding: utf-8 -*-
"""R88：海岛空坡补动态植被/礁石，先做 c2/c3 的轮廓层。

只加 prop_dynamic，不碰 brush/lightmap；随后用 vbsp -onlyents 更新实体，
保留 HDR/PVS，不需要重新烘焙整张图。所有落点从 BSP 的 island_grass 面
向下取样，避开出生点、已有道具和沙路。
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
from collections import Counter
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP

from plan_round7 import face_verts, model_hull, point_in_face, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
BACKUP = MAPS / "r88_before"
OUT = ROOT / "reports" / "compile_test" / "r88_build"

# 机位与视线方向：与 R87 体检机位一致，保证补的细节出现在截图里。
CAMS = {
    "island_c1": ((2841.5, -339.8, 1100.0), 119.4, 30),
    "island_c2": ((-2318.3, -2374.8, 1550.0), 52.2, 95),
    "island_c3": ((-2122.0, -2122.0, 950.0), 45.0, 95),
}

# 模型、数量权重、缩放范围、是否投射阴影。
PALETTE = [
    ("models/props_foliage/swamp_rock02_grass.mdl", 28, (0.70, 1.05), True),
    ("models/props_foliage/swamp_rock01_grass.mdl", 18, (0.75, 1.15), True),
    ("models/props_foliage/urban_bush01.mdl", 22, (0.85, 1.25), False),
    ("models/props_foliage/mall_grass_bush01.mdl", 14, (0.90, 1.30), False),
    ("models/props_foliage/urban_palm01_medium.mdl", 8, (0.80, 1.05), True),
    ("models/props_foliage/old_tree01.mdl", 6, (0.62, 0.82), True),
    ("models/props_foliage/urban_trees_cluster02.mdl", 4, (0.62, 0.82), True),
]


def plan_theme(name: str) -> list[tuple]:
    count = CAMS[name][2]
    # 先保证每种模型至少出现一次，再按权重补足；
    # 否则小图只拿到前两种岩石，永远不会有树/棕榈/灌丛。
    base = [(model, scale, shadows) for model, _, scale, shadows in PALETTE]
    rows = list(base)
    for model, weight, scale, shadows in PALETTE:
        rows.extend([(model, scale, shadows)] * max(0, weight - 1))
    picks = []
    i = 0
    while len(picks) < count:
        picks.append(rows[i % len(rows)])
        i += 1
    return picks


def floor_at_xy(bsp: BSP, x: float, y: float, z_start: float = 3600.0, z_min: float = -100.0):
    """向下取最高的可站立面，返回 (z, material)。"""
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


def main() -> None:
    parser = argparse.ArgumentParser(description="R88 海岛补景")
    parser.add_argument("--only", default="", help="只处理这些图，逗号分隔")
    args = parser.parse_args()
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    report = []

    for name, (cam, yaw, count) in CAMS.items():
        if only and name not in only:
            continue
        vmf_path = CAMPAIGN / f"{name}.vmf"
        bsp_path = CAMPAIGN / f"{name}.bsp"
        if not vmf_path.exists() or not bsp_path.exists():
            print(name, "SKIP missing", flush=True)
            continue
        # 备份只保留第一次的改前现场，二次补景不能覆盖真正的原始版本。
        if not (BACKUP / f"{name}.vmf").exists():
            shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
        if not (BACKUP / f"{name}.bsp").exists():
            shutil.copy2(bsp_path, BACKUP / f"{name}.bsp")

        vmf = VMF.parse(vmf_path)
        bsp = BSP(str(bsp_path))
        spawn = next(
            (tuple(map(float, e["origin"].split())) for e in vmf.entities
             if e["classname"] == "info_player_start"),
            (0, 0, 0),
        )
        existing = []
        for e in vmf.entities:
            if e["classname"].casefold().startswith("prop_"):
                try:
                    existing.append(tuple(map(float, e["origin"].split())))
                except (KeyError, ValueError):
                    pass

        # 视线方向：Source yaw 0 指向 +X，yaw 90 指向 +Y。
        fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        grid = 110
        candidates = []
        for gx in range(int(cam[0] - 3000), int(cam[0] + 3000), grid):
            for gy in range(int(cam[1] - 3000), int(cam[1] + 3000), grid):
                dx, dy = gx - cam[0], gy - cam[1]
                dist = math.hypot(dx, dy)
                if not (420 < dist < 2900):
                    continue
                if (dx * fx + dy * fy) / max(dist, 1) < 0.08:
                    continue
                f = floor_at_xy(bsp, gx, gy)
                if not f:
                    continue
                z, mat = f
                if "island_grass" not in mat.lower():
                    continue
                if abs(z - spawn[2]) < 40 and math.hypot(gx - spawn[0], gy - spawn[1]) < 500:
                    continue
                if any(math.hypot(gx - p[0], gy - p[1]) < 110 for p in existing):
                    continue
                candidates.append((gx, gy, z, mat))
        rng = random.Random(8800 + sum(map(ord, name)))
        rng.shuffle(candidates)

        chosen = []
        for x, y, z, mat in candidates:
            if any(math.hypot(x - q[0], y - q[1]) < 150 for q in chosen):
                continue
            if any(math.hypot(x - p[0], y - p[1]) < 120 for p in existing):
                continue
            chosen.append((x, y, z, mat))
            if len(chosen) >= count:
                break

        palette = plan_theme(name)
        added = []
        for i, (x, y, z, mat) in enumerate(chosen):
            model, scale_range, shadows = palette[i]
            scale = rng.uniform(*scale_range)
            hmin, _ = model_hull(model)
            # 模型原点抬高，让底部贴住岛面；岩石 hmin 为负，不能直接放 z。
            oz = z - hmin[2] * scale + 2.0
            yaw_deg = rng.uniform(0, 360)
            vmf.create_ent(
                "prop_dynamic",
                model=model,
                origin=f"{x:.2f} {y:.2f} {oz:.2f}",
                angles=f"0 {yaw_deg:.2f} 0",
                modelscale=f"{scale:.3f}",
                skin="0",
                solid="0",
                disableshadows="0" if shadows else "1",
                disableselfshadowing="1",
                fadescale="1",
                fademaxdist="3000",
                targetname=f"r88_island_{name}_{i:03d}",
            )
            added.append({
                "model": model, "origin": [round(x, 2), round(y, 2), round(oz, 2)],
                "scale": round(scale, 3), "shadows": shadows, "floor": mat,
            })

        vmf_path.write_text(vmf.export(inc_version=False), encoding="cp1251")
        report.append({
            "map": name, "spawn": list(spawn), "camera": list(cam), "yaw": yaw,
            "candidates": len(candidates), "added": len(added),
            "models": dict(Counter(a["model"] for a in added)),
            "props": added,
        })
        print(name, "candidates", len(candidates), "added", len(added), flush=True)

    (OUT / "r88_build.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT / "r88_build.json", "maps", len(report), flush=True)


if __name__ == "__main__":
    main()
