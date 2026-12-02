# R184：校验楼梯扶手是否只落在踏步外缘，并对比备份前后的 brush/实体数量。
# 只看 VMF 几何与编译统计，不依赖游戏启动；游戏启动仍在随机 0x80000003，另行记录。
from __future__ import annotations

import json
import struct
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "maze_route_shape.vmf"
ROUTE = ROOT / "maps" / "maze_route_shape.route.json"
BACKUP = Path(r"D:\L4D2_Work\r184_route_stair_handrail_20261129-1605\maze_route_shape.vmf")
BSP = ROOT / "maps" / "maze_route_shape.bsp"
OUT = ROOT / "reports" / "r184_handrail_validate.json"


def brush_boxes(vmf_path: Path) -> tuple[list[tuple[float, ...]], dict[str, int]]:
    """读 VMF，返回每个 brush 的包围盒和材质计数。"""
    vmf = VMF.parse(str(vmf_path))
    boxes = []
    mats: dict[str, int] = {}
    for brush in vmf.brushes:
        lo, hi = brush.get_bbox()
        mat = brush.sides[0].mat if brush.sides else ""
        boxes.append((round(lo.x, 3), round(lo.y, 3), round(lo.z, 3),
                      round(hi.x, 3), round(hi.y, 3), round(hi.z, 3), mat))
        mats[mat] = mats.get(mat, 0) + 1
    return boxes, mats


def bsp_ents(path: Path) -> tuple[int, int]:
    """读 BSP 实体块，返回字节数与 info_player_start 数量。"""
    data = path.read_bytes()
    off, length = struct.unpack_from("<ii", data, 12)
    text = data[off:off + length].decode("utf-8", "ignore")
    return length, text.count('"classname" "info_player_start"')


def main() -> int:
    route = json.loads(ROUTE.read_text(encoding="utf8"))
    vert = route["quest"]["vertical"]
    stairs = vert["stairs"]
    axis = vert["axis"]
    metal = "metal/metalwall003a"  # city 主题 support 材质，扶手沿用同一金属

    boxes, _ = brush_boxes(MAP)
    old_boxes, old_mats = brush_boxes(BACKUP)
    expected = set()
    for s in stairs:
        x0, y0, x1, y1, z = s
        if axis == "y":
            for rx in (x0, x1 - 8):
                expected.add((rx, y0, z, rx + 8, y1, z + 40, metal))
        else:
            for ry in (y0, y1 - 8):
                expected.add((x0, ry, z, x1, ry + 8, z + 40, metal))
    found = {b for b in boxes if b in expected}
    extra_metal = [
        b for b in boxes
        if b[6] == metal and b[2] >= min(s[4] for s in stairs)
        and b[2] <= max(s[4] + 40 for s in stairs)
        and b[0] >= min(s[0] for s in stairs) and b[3] <= max(s[2] for s in stairs)
        and b not in expected and b not in old_boxes
    ]
    # 校验扶手不侵入台阶中线：每段扶手 8 宽，两级总计 16，中央净宽 512-16=496。
    center_gap = min((s[2] - s[0]) - 16 for s in stairs)
    ents_new = len(VMF.parse(str(MAP)).entities)
    ents_old = len(VMF.parse(str(BACKUP)).entities)
    ent_bytes, spawn_count = bsp_ents(BSP)
    result = {
        "pass": not extra_metal and len(found) == 32 and center_gap >= 496,
        "map": "maze_route_shape",
        "route_path_cells": len(route["quest"]["pathCells"]),
        "stair_count": len(stairs),
        "axis": axis,
        "expected_handrails": 32,
        "found_handrails": len(found),
        "extra_metal_near_stairs": len(extra_metal),
        "center_clear_width": center_gap,
        "handrail_spec": "8 wide x 40 high, sits on each step top, only at two outer edges",
        "brush_count_before": len(old_boxes),
        "brush_count_after": len(boxes),
        "brush_delta": len(boxes) - len(old_boxes),
        "entity_count_before": ents_old,
        "entity_count_after": ents_new,
        "bsp_entity_bytes": ent_bytes,
        "bsp_player_start_count": spawn_count,
        "metal_brush_before": old_mats.get(metal, 0),
        "metal_brush_after": _mats_after(boxes, metal),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


def _mats_after(boxes: list[tuple[float, ...]], mat: str) -> int:
    """统计指定材质的 brush 数量。"""
    return sum(1 for b in boxes if b[6] == mat)


if __name__ == "__main__":
    raise SystemExit(main())
