# -*- coding: utf-8 -*-
"""只读：复校验第六批手选落点（贴地、四角、视线、FOV、最近道具距离）。"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round6 import MODEL_HALF, MODEL_HULL_MIN, TASKS, existing_props, fov_ok, line_of_sight, point_in_face, solid_at  # noqa: E402
from srctools import Vec  # noqa: E402
from srctools.bsp import BSP  # noqa: E402

# 手选点：优先靠近现有小簇 150~170 单位，保持“同一堆杂物”的视觉关系。
POINTS = {
    "skyscraper_c1": (-2280, -2030, 601.7, "c1_detail_pallet", "models/props_junk/wood_pallet001a.mdl"),
    "skyscraper_c2": (1765, 1890, 382.7, "c2_detail_pallet", "models/props_junk/wood_pallet001a.mdl"),
    "skyscraper_c3": (1640, 1790, 397.5, "c3_detail_tire", "models/props_urban/tire001.mdl"),
    "island_c1": (1590, 290, 694.3, "i1_detail_tire", "models/props_urban/tire001.mdl"),
    "island_c2": (-1735, -1985, 1223.6, "i2_detail_trash", "models/props_junk/trashcluster01b.mdl"),
    "island_c3": (1940, 1915, 865.8, "i3_detail_pallet", "models/props_junk/wood_pallet001a.mdl"),
    "wheat_c1": (2690, 1315, 536.5, "wheat_detail_tire", "models/props_urban/tire001.mdl"),
    "wheat_c1_hay2": (1815, 2790, 522.1, "wheat_detail_hay2", "models/props_unique/haybails_single.mdl"),
}


def find_floor_near(bsp, x: float, y: float, ref_z: float):
    """在参考高度 ±60 内找最高地面，避免选到上层屋顶/长椅。"""
    origin = Vec(x, y, ref_z + 500)
    down = Vec(0, 0, -1)
    best = None
    for face in bsp.faces:
        normal = face.plane.normal
        if normal.z < 0.5:
            continue
        mat = str(face.texinfo.mat)
        if mat.lower().startswith("tools/") or "trigger" in mat.lower() or "skybox" in mat.lower():
            continue
        denom = normal.dot(down)
        if abs(denom) < 1e-6:
            continue
        t = (face.plane.dist - normal.dot(origin)) / denom
        if t <= 0:
            continue
        point = origin + down * t
        if not point_in_face(face, point):
            continue
        z = origin.z - t
        if abs(z - ref_z) > 60:
            continue
        if best is None or z > best[0]:
            best = (z, mat)
    return best


def main() -> int:
    out = {}
    # 农场有两个点，按 key 映射到同一条 task 配置。
    task_by_key = {}
    for cfg in TASKS:
        task_by_key[f"{cfg['map']}:{cfg['target']}"] = cfg
    for key, (x, y, ref_z, target, model) in POINTS.items():
        map_name = key.split("_hay2")[0] if key.endswith("_hay2") else key
        cfg = task_by_key[f"{map_name}:{target}"]
        bsp = BSP(cfg["bsp"])
        floor = find_floor_near(bsp, x, y, ref_z)
        if floor is None:
            print(f"[FAIL] {key} 找不到参考高度附近的地面")
            out[key] = {"target": target, "status": "NO_FLOOR"}
            continue
        floor_z, mat = floor
        z_model = floor_z - MODEL_HULL_MIN[model] + 0.5
        half_x, half_y = MODEL_HALF[model]
        samples = [(x, y)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                samples.append((x + sx * half_x, y + sy * half_y))
        solid_hits = [[round(sx, 1), round(sy, 1)] for sx, sy in samples if solid_at(bsp, sx, sy, z_model + 30)]
        target_pos = (x, y, z_model + 40)
        los = line_of_sight(bsp, cfg["camera"], target_pos)
        fov = fov_ok(cfg["camera"], cfg["yaw"], target_pos)
        props = existing_props(cfg["bsp"])
        nearest = None
        for px, py, pz, pm in props:
            if abs(pz - floor_z) > 160:
                continue
            dist = math.hypot(px - x, py - y)
            if nearest is None or dist < nearest[0]:
                nearest = (dist, pm)
        status = "OK" if not solid_hits and los and fov and nearest and nearest[0] >= 120 else "FAIL"
        out[key] = {
            "map": map_name,
            "target": target,
            "model": model,
            "x": x,
            "y": y,
            "floor_z": round(floor_z, 2),
            "z": round(z_model, 2),
            "floor_mat": mat,
            "solid_hits": solid_hits,
            "line_of_sight": los,
            "fov_ok": fov,
            "nearest_dist": None if nearest is None else round(nearest[0], 1),
            "nearest_model": None if nearest is None else nearest[1],
            "status": status,
        }
        print(
            f"{key:22s} {status:4s} ({x},{y}) floor={floor_z:.1f} z={z_model:.1f} "
            f"solid={len(solid_hits)} los={los} fov={fov} nearest={nearest[0] if nearest else -1:.1f}"
        )
    out_path = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\all_maps_detail_round6_points_20261122.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0 if all(v.get("status") == "OK" for v in out.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
