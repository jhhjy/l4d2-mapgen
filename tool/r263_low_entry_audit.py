# -*- coding: utf-8 -*-
"""R263：maze_alone 低区 z0 侧向入口只读审计。

目的：
- 找出 x2050..2350 / y1440..1650 / z0..260 范围内的世界 brush 与实体；
- 用 BSP 实际 brush 平面做点包含测试，确认低区地面到钢坡底的通道是否被
  实体墙、栏杆、道具或坡体自身侧面挡住；
- 不改 VMF/BSP/NAV，不启动游戏或编译进程。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r263_low_entry_audit.json"

REGION = (2050.0, 1440.0, 0.0, 2350.0, 1650.0, 260.0)


def in_region(bb: tuple[Vec, Vec]) -> bool:
    """轴对齐包围盒是否与审计区域相交。"""
    lo, hi = bb
    r = REGION
    return not (hi.x < r[0] or lo.x > r[3] or hi.y < r[1] or lo.y > r[4] or hi.z < r[2] or lo.z > r[5])


def contains(brush, p: Vec) -> bool:
    """BSP brush 平面法线朝外：n·p <= dist 视为在实体内部。"""
    for side in brush.sides:
        n = side.plane.normal
        if n.dot(p) > side.plane.dist + 0.1:
            return False
    return True


def main() -> int:
    """输出世界 brush、附近实体与候选点碰撞结果。"""
    doc = VMF.parse(VMF_PATH)
    world_rows = []
    for solid in doc.brushes:
        bb = solid.get_bbox()
        if not in_region(bb):
            continue
        lo, hi = bb
        world_rows.append({
            "id": solid.id,
            "bbox": [round(v, 2) for v in (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)],
            "materials": sorted({str(side.mat) for side in solid.sides}),
            "sides": len(solid.sides),
        })
    world_rows.sort(key=lambda r: (r["bbox"][2], r["bbox"][1], r["bbox"][0], r["id"]))

    entity_rows = []
    for ent in doc.entities:
        if "origin" not in ent:
            continue
        origin = ent.get_origin()
        if not (REGION[0] <= origin.x <= REGION[3] and REGION[1] <= origin.y <= REGION[4]):
            continue
        entity_rows.append({
            "classname": ent["classname"],
            "targetname": ent.get("targetname", ""),
            "origin": [round(origin.x, 2), round(origin.y, 2), round(origin.z, 2)],
            "model": ent.get("model", ""),
            "angles": ent.get("angles", ""),
        })
    entity_rows.sort(key=lambda r: (r["origin"][1], r["origin"][0], r["classname"]))

    bsp = BSP(BSP_PATH)
    grid = []
    # z=1 是 BOT 脚底高度；z=20 检查低处是否有悬空实体阻挡上身。
    for z in (1, 20):
        for x in range(2160, 2291, 10):
            for y in range(1490, 1621, 10):
                p = Vec(float(x), float(y), float(z))
                hits = []
                for idx, brush in enumerate(bsp.brushes):
                    if not contains(brush, p):
                        continue
                    mats = sorted({str(side.texinfo._info.mat) for side in brush.sides})
                    # trigger 不是实体碰撞，单独标记但不算阻挡。
                    if "TOOLS/TOOLSTRIGGER" in mats:
                        continue
                    hits.append({"index": idx, "contents": str(brush.contents), "materials": mats})
                grid.append({
                    "x": x, "y": y, "z": z,
                    "blocked": bool(hits),
                    "hits": hits,
                })

    result = {
        "vmf": str(VMF_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "bsp": str(BSP_PATH),
        "bsp_bytes": BSP_PATH.stat().st_size,
        "region": list(REGION),
        "world_brushes": world_rows,
        "entities": entity_rows,
        "bsp_points": grid,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"world_brushes={len(world_rows)} entities={len(entity_rows)} grid={len(grid)} out={OUT}")

    # 只打印通道附近最关键的 brush，避免刷屏。
    for r in world_rows:
        b = r["bbox"]
        if b[0] <= 2290 and b[3] >= 2170 and b[1] <= 1620 and b[4] >= 1500 and b[2] <= 100:
            print(f"W id={r['id']:5d} bbox={b} mat={','.join(r['materials'])}")
    for e in entity_rows:
        print(f"E {e['classname']:20s} origin={e['origin']} model={e['model']}")

    # 打印 y1500..1600、x2180..2260 的碰撞格子；O 为可走，X 为实体阻挡。
    for z in (1, 20):
        print(f"--- z={z} x2180..2260 y1500..1600 ---")
        for y in range(1600, 1499, -10):
            line = []
            for x in range(2180, 2261, 10):
                cell = next(c for c in grid if c["x"] == x and c["y"] == y and c["z"] == z)
                line.append("X" if cell["blocked"] else "O")
            print(f"y={y:4d} " + "".join(line))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
