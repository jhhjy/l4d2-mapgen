# -*- coding: utf-8 -*-
# R517 腿I：两间房（起点安全室 / 救援室）洞口与墙体几何量测脚本（只读）
# 从 worldspawn 刷子 bbox 推算：门洞净宽/净高、墙厚、两侧地面标高（推门槛）。
import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.vmf import VMF

VMF_PATH = Path(r"D:\L4D2_Work\_r517\rp5_takeover\r517_rp5_first_takeover_c32.vmf")
OUT = Path(r"D:\L4D2_Work\_r517\observe\saferoom_door\room_measure.json")

# 两间房的 paint 盒（来自 VMF func_nav_attribute_region 实测）
ROOMS = {
    "start_safe_room": {
        "xmin": 2125.17, "xmax": 2525.17,
        "ymin": -738.71, "ymax": -338.71,
        "floor_z": 1276.0,
    },
    "rescue_room": {
        "xmin": -2778.75, "xmax": -2378.75,
        "ymin": -764.14, "ymax": -364.14,
        "floor_z": 1276.0,
    },
}


def solids_in_window(world, xmin, xmax, ymin, ymax, zpad=256):
    """收集与窗口相交的世界刷子，返回 bbox 列表。"""
    out = []
    for solid in world.solids:
        mn, mx = solid.get_bbox()
        if (mx[0] >= xmin - zpad and mn[0] <= xmax + zpad and
                mx[1] >= ymin - zpad and mn[1] <= ymax + zpad and
                mx[2] >= -10000 and mn[2] <= 10000):
            out.append({
                "id": solid.id,
                "bbox": [[round(v, 2) for v in mn], [round(v, 2) for v in mx]],
            })
    return out


def main():
    vmf = VMF.parse(str(VMF_PATH))
    world = vmf.spawn
    report = {}
    for name, box in ROOMS.items():
        solids = solids_in_window(
            world, box["xmin"], box["xmax"], box["ymin"], box["ymax"])
        # 按 Z 排序，便于人工看楼层
        solids.sort(key=lambda s: s["bbox"][0][2])
        report[name] = {"paint_box": box, "solids": solids}

    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, data in report.items():
        print(f"== {name}: {len(data['solids'])} solids ==")
        for s in data["solids"]:
            mn, mx = s["bbox"]
            print(f"  id={s['id']:>5}  x[{mn[0]:.2f},{mx[0]:.2f}] "
                  f"y[{mn[1]:.2f},{mx[1]:.2f}] z[{mn[2]:.2f},{mx[2]:.2f}]")


if __name__ == "__main__":
    main()
