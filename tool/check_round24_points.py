# -*- coding: utf-8 -*-
"""第二十四批落点终检：四图各 1 件，检查贴地、包围盒全高、最近道具、LOS/FOV。"""
from __future__ import annotations

import json
import math
from pathlib import Path

from plan_round7 import (
    ROOT,
    BSP,
    existing_props,
    find_floor,
    fov_ok,
    line_of_sight,
    model_hull,
    solid_at,
)

PLAN = ROOT / "reports" / "all_maps_detail_plan_round24_20261123.json"
OUT = ROOT / "reports" / "all_maps_detail_round24_points_20261123.json"

# 每图验收机位（脚位）与朝向；shot_details.ps1 会在此基础上回读眼位。
CAMS = {
    "skyscraper_c1": ((-2500, -2200, 700), 70),
    "skyscraper_c2": ((1980, 1900, 460), 160),
    "skyscraper_c3": ((1500, 2450, 480), 290),
    "metro_c1": ((-1400, -1150, -610), 45),
}


def rotated_half(hmin, hmax, yaw: float):
    """按真实 yaw 计算模型平面保守半宽/半长。"""
    hx = max(abs(hmin[0]), abs(hmax[0]))
    hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw)
    c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx * c + hy * s, hx * s + hy * c


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    results = []
    all_ok = True
    for map_name, cfg in plan["maps"].items():
        item = cfg["add"][0]
        x, y, z = item["x"], item["y"], item["z"]
        yaw = item["yaw"]
        model = item["model"]
        target = item["target"]
        bsp_path = Path(cfg["bsp"])
        vmf_path = Path(cfg["vmf"])
        bsp = BSP(bsp_path)
        props = existing_props(bsp_path)
        hmin, hmax = model_hull(model)
        half_x, half_y = rotated_half(hmin, hmax, yaw)
        expected_floor = z + hmin[2] - 0.5
        floor = find_floor(bsp, x, y, z + 900, expected_floor)
        checks = {"floor": False, "no_solid": False, "nearest": False, "los": False, "fov": False, "unique": False}
        notes = []

        if floor is None:
            notes.append("找不到地面")
            floor_z = None
            mat = None
        else:
            floor_z, mat = floor
            if abs(floor_z - expected_floor) <= 1.0:
                checks["floor"] = True
            else:
                notes.append(f"地面 {floor_z:.2f} 与期望 {expected_floor:.2f} 不符")

        bad = []
        # 按模型总高分几层检查，避免只查底部漏掉上半截穿墙/嵌梁
        top_height = hmax[2] - hmin[2]
        sample_heights = sorted({
            4.0,
            round(top_height * 0.25, 2),
            round(top_height * 0.5, 2),
            round(top_height * 0.75, 2),
            round(top_height - 4.0, 2),
        })
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                for dz in sample_heights:
                    zz = z + max(0.0, dz)
                    if solid_at(bsp, x + sx * half_x, y + sy * half_y, zz):
                        bad.append([sx, sy, round(zz, 2)])
        if not bad:
            checks["no_solid"] = True
        else:
            notes.append(f"包围盒 {len(bad)} 个点落入 SOLID")

        nearest = None
        if floor_z is not None:
            for px, py, pz, pm, pc in props:
                if abs(pz - floor_z) > 160:
                    continue
                # 跳过本批刚写入的同一实体，避免“最近道具=自己”
                if math.hypot(px - x, py - y) < 1.5 and pm == model:
                    continue
                dist = math.hypot(px - x, py - y)
                if nearest is None or dist < nearest[0]:
                    nearest = (dist, pm, pz)
        if nearest and 70 <= nearest[0] <= 230:
            checks["nearest"] = True
        else:
            notes.append(f"最近道具距离异常: {nearest}")

        camera, cam_yaw = CAMS[map_name]
        target_point = (x, y, z + 20)
        checks["los"] = line_of_sight(bsp, camera, target_point)
        checks["fov"] = fov_ok(camera, cam_yaw, target_point)
        cam_dist = math.dist(camera, target_point)
        if not checks["los"]:
            notes.append("机位到落点被 BSP 实体挡")
        if not checks["fov"]:
            notes.append("落点超出机位 FOV")
        if not (120 <= cam_dist <= 900):
            notes.append(f"机位距离 {cam_dist:.1f} 超出 120~900")

        vmf_text = vmf_path.read_text(encoding="utf-8", errors="replace")
        bsp_text = bsp_path.read_bytes()
        # 唯一性：VMF 与 BSP 的 ENTITIES 各恰好 1 次
        vmf_count = vmf_text.count(f'"targetname" "{target}"')
        bsp_count = bsp_text.count(f'"targetname" "{target}"'.encode("latin-1"))
        checks["unique"] = vmf_count == 1 and bsp_count == 1
        if not checks["unique"]:
            notes.append(f"targetname 次数异常 VMF={vmf_count} BSP={bsp_count}")

        ok = all(checks.values())
        all_ok = all_ok and ok
        results.append(
            {
                "map": map_name,
                "target": target,
                "model": model,
                "x": x,
                "y": y,
                "z": z,
                "yaw": yaw,
                "hull_min": list(hmin),
                "hull_max": list(hmax),
                "half_x": round(half_x, 2),
                "half_y": round(half_y, 2),
                "sample_heights": sample_heights,
                "floor_z": floor_z,
                "floor_mat": mat,
                "expected_floor": round(expected_floor, 3),
                "nearest_dist": round(nearest[0], 2) if nearest else None,
                "nearest_model": nearest[1] if nearest else None,
                "camera": list(camera),
                "camera_yaw": cam_yaw,
                "cam_dist": round(cam_dist, 2),
                "checks": checks,
                "ok": ok,
                "notes": notes,
            }
        )
        print(
            f"{map_name:15s} {target:24s} ok={ok} floor={checks['floor']} solid={checks['no_solid']} "
            f"nearest={checks['nearest']} los={checks['los']} fov={checks['fov']} unique={checks['unique']} "
            f"dist={cam_dist:.1f} nearest="
            + (f"{nearest[0]:.1f} {nearest[1]}" if nearest else "None")
        )

    OUT.write_text(json.dumps({"all_ok": all_ok, "checks": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT} all_ok={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
