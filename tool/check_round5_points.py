# -*- coding: utf-8 -*-
"""只读校验第五批手选落点：贴地、四角不实心、视线不被挡、距离合理。"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan_round5 import (  # noqa: E402
    MAPS,
    MODEL_HALF,
    MODEL_HULL_MIN,
    existing_props,
    fov_ok,
    line_of_sight,
    solid_at,
)
from srctools.bsp import BSP  # noqa: E402

# 手选点：都放在现有细节道具旁边 100~200 单位，形成自然小堆。
POINTS = {
    "metro_c1": (-1150, -1200, -760.38, "m1_detail_crate", "models/props_junk/plasticcrate01a.mdl"),
    "metro_c2": (-2750, 500, -659.77, "m2_detail_trash", "models/props_junk/trashcluster01b.mdl"),
    "metro_c3": (-2650, 350, -659.77, "m3_detail_trash", "models/props_junk/trashcluster01b.mdl"),
    "island_c1": (1750, 300, 689.78, "i1_detail_pallet", "models/props_junk/wood_pallet001a.mdl"),
    "island_c2": (-1850, -2100, 1228.51, "i2_detail_crate", "models/props_junk/plasticcrate01a.mdl"),
    "island_c3": (2150, 1750, 869.54, "i3_detail_crate", "models/props_junk/plasticcrate01a.mdl"),
}


def find_floor_near(bsp, x: float, y: float, ref_z: float):
    """在参考高度 ±60 内找最高地面，避免选到上层屋顶/长椅。"""
    from srctools import Vec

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
        # 复用 plan_round5 的多边形判断
        from plan_round5 import point_in_face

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
    for name, (x, y, ref_z, target, model) in POINTS.items():
        cfg = MAPS[name]
        bsp = BSP(cfg["bsp"])
        floor = find_floor_near(bsp, x, y, ref_z)
        if floor is None:
            print(f"[FAIL] {name} 找不到参考高度附近的地面")
            out[name] = {"target": target, "status": "NO_FLOOR"}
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
        status = "OK" if not solid_hits and los and fov else "FAIL"
        out[name] = {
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
            f"{name:12s} {status:4s} ({x},{y}) floor={floor_z:.1f} z={z_model:.1f} "
            f"solid={len(solid_hits)} los={los} fov={fov} nearest={nearest[0] if nearest else -1:.1f}"
        )
    out_path = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\all_maps_detail_round5_points_20261122.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {out_path}")
    return 0 if all(v.get("status") == "OK" for v in out.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
