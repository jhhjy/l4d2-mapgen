# -*- coding: utf-8 -*-
# R243：metro_c3 四部电梯落客边缘黄色警示带（非实体 func_brush）
#
# 设计依据：
# - func_elevator 的 car 地台顶面 z=-748，周边站厅地面 z=-764，实际高差 16 单位；
# - 站厅没有真实轨道/站台边，原本的“站台黄线/盲道”前提不成立，改做电梯落客边缘；
# - 用 10 单位宽、1 单位高的黄色警示带勾出四部电梯的地面轮廓；
# - 用 func_brush + solidity=1（Never Solid），避免碰撞与 NAV 变更；
# - 不改电梯 brush、不移动按钮、不跑 nav_generate。
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r243_metro_c3_threshold_patch.json"
BACKUP = Path(r"D:\L4D2_Work\r243_metro_c3_threshold_20261201-063517")
YELLOW = "concrete/street_overlay_parkingstripe"
NODRAW = "TOOLS/TOOLSNODRAW"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def balanced(src: str, start: int) -> tuple[int, str]:
    """从 start 处的 { 开始，返回配对 } 后的位置和块。"""
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError("unbalanced block")


def top_keys(block: str) -> dict[str, str]:
    """读实体块第一层键值，避免把 solid/connections 的键算进来。"""
    if block.startswith("{") and block.endswith("}"):
        block = block[1:-1]
    out: dict[str, str] = {}
    i = depth = 0
    while i < len(block):
        ch = block[i]
        if ch == "{":
            depth += 1
            i += 1
        elif ch == "}":
            depth -= 1
            i += 1
        elif depth == 0 and ch == '"':
            j = block.find('"', i + 1)
            if j < 0:
                break
            k = j + 1
            while k < len(block) and block[k].isspace():
                k += 1
            if k >= len(block) or block[k] != '"':
                i = k
                continue
            l = block.find('"', k + 1)
            if l < 0:
                break
            out.setdefault(block[i + 1:j], block[k + 1:l])
            i = l + 1
        else:
            i += 1
    return out


def solid_bbox(block: str):
    pts = []
    for m in re.finditer(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"', block):
        for g in m.groups():
            pts.append(tuple(float(v) for v in g.split()))
    if not pts:
        return None
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def make_side(side_id: int, points, material: str, top: bool) -> str:
    """生成一个轴对齐 brush 面；top 使用地面纹理，其余 NODRAW。"""
    p1, p2, p3 = points
    if top:
        uaxis = "[1 0 0 0] 0.25"
        vaxis = "[0 -1 0 0] 0.25"
    else:
        uaxis = "[1 0 0 0] 0.25"
        vaxis = "[0 0 -1 0] 0.25"
    return f'''\tside
\t{{
\t\t"id" "{side_id}"
\t\t"plane" "({p1[0]:.1f} {p1[1]:.1f} {p1[2]:.1f}) ({p2[0]:.1f} {p2[1]:.1f} {p2[2]:.1f}) ({p3[0]:.1f} {p3[1]:.1f} {p3[2]:.1f})"
\t\t"material" "{material}"
\t\t"uaxis" "{uaxis}"
\t\t"vaxis" "{vaxis}"
\t\t"rotation" "0"
\t\t"lightmapscale" "16"
\t\t"smoothing_groups" "0"
\t}}
'''


def make_box(box_id: int, b, next_side: list[int]) -> str:
    """按 min/max 生成六面盒；顶面黄色，其他面 NODRAW。"""
    minx, maxx, miny, maxy, minz, maxz = b
    raw_sides = [
        # bottom -Z
        ((minx, miny, minz), (minx, maxy, minz), (maxx, maxy, minz), NODRAW, False),
        # top +Z
        ((minx, miny, maxz), (maxx, miny, maxz), (maxx, maxy, maxz), YELLOW, True),
        # south -Y
        ((minx, miny, minz), (maxx, miny, minz), (maxx, miny, maxz), NODRAW, False),
        # north +Y
        ((minx, maxy, minz), (minx, maxy, maxz), (maxx, maxy, maxz), NODRAW, False),
        # west -X
        ((minx, miny, minz), (minx, miny, maxz), (minx, maxy, maxz), NODRAW, False),
        # east +X
        ((maxx, miny, minz), (maxx, maxy, minz), (maxx, maxy, maxz), NODRAW, False),
    ]
    body = f'''\tsolid
\t{{
\t\t"id" "{box_id}"
'''
    for pts, mat, is_top in [((x[0], x[1], x[2]), x[3], x[4]) for x in raw_sides]:
        body += make_side(next_side[0], pts, mat, is_top)
        next_side[0] += 1
    body += "\t}\n"
    return body


def car_bboxes(src: str):
    """读取 func_elevator 的 car 地板 brush 包围盒。"""
    out = []
    for m in re.finditer(r"entity\s*\{", src):
        _, eb = balanced(src, m.end() - 1)
        kv = top_keys(eb)
        if kv.get("classname") != "func_elevator":
            continue
        # func_elevator 只含一个 car floor solid；取其中的第一个实体 solid。
        sm = re.search(r"solid\s*\{", eb)
        if not sm:
            continue
        _, sb = balanced(eb, sm.end() - 1)
        bb = solid_bbox(sb)
        if bb:
            out.append({"targetname": kv.get("targetname", ""), "bbox": bb})
    return out


def frame_boxes(bb, width=10.0, top_z=-763.0, bottom_z=-764.0):
    """生成围绕 car 的四条带状边框，四角用东西带补满。"""
    minx, maxx, miny, maxy = bb[0], bb[1], bb[2], bb[3]
    # south / north 横带；west / east 竖带延伸到角外，保证四角连续。
    return [
        (minx, maxx, miny - width, miny, bottom_z, top_z),
        (minx, maxx, maxy, maxy + width, bottom_z, top_z),
        (minx - width, minx, miny - width, maxy + width, bottom_z, top_z),
        (maxx, maxx + width, miny - width, maxy + width, bottom_z, top_z),
    ]


def main() -> int:
    if not BACKUP.exists():
        raise RuntimeError("R243 备份不存在，拒绝改写")
    src = VMF.read_text(encoding="utf-8")
    if "r243_elevator_threshold_yellow" in src:
        raise RuntimeError("VMF 已存在 R243 标记，拒绝重复注入")

    cars = car_bboxes(src)
    if len(cars) != 4:
        raise RuntimeError(f"func_elevator 数量 {len(cars)}，预期 4")

    # 取当前最大 id 后分段分配：实体、solid、side 各自使用一大段，避免撞 id。
    ids = [int(x) for x in re.findall(r'"id" "(\d+)"', src)]
    base = max(ids) + 1
    ent_id = base
    solid_next = base + 10000
    side_counter = [base + 20000]

    solids = []
    for ci, car in enumerate(cars):
        for bi, b in enumerate(frame_boxes(car["bbox"])):
            solids.append(make_box(solid_next, b, side_counter))
            solid_next += 1

    block = (
        "entity\n{\n"
        f'\t"id" "{ent_id}"\n'
        '\t"classname" "func_brush"\n'
        '\t"targetname" "r243_elevator_threshold_yellow"\n'
        '\t"solidity" "1"\n'
        '\t"solidbsp" "0"\n'
        '\t"vrad_brush_cast_shadows" "0"\n'
        '\t"spawnflags" "2"\n'
        '\t"rendermode" "0"\n'
        '\t"renderamt" "255"\n'
        + ''.join(solids)
        + "}\n"
    )

    # 插在根级 cameras 段之前，保证不落进任何实体块内部。
    marker = "\ncameras\n{"
    pos = src.rfind(marker)
    if pos < 0:
        raise RuntimeError("找不到根级 cameras 段")
    new_src = src[:pos + 1] + block + src[pos + 1:]
    VMF.write_text(new_src, encoding="utf-8")

    # 回读计数，不依赖写前字符串。
    check = VMF.read_text(encoding="utf-8")
    solid_count = len(re.findall(r'"r243_elevator_threshold_yellow"', check))
    brush_solids = check[check.find('"r243_elevator_threshold_yellow"'):]
    brush_solids = brush_solids[:brush_solids.find("\ncameras\n{")]
    audit = {
        "round": "R243",
        "map": "metro_c3",
        "change": "4 elevator landing edges: 10-unit wide, 1-unit high non-solid yellow warning frame",
        "backup": str(BACKUP),
        "vmf_before": {"bytes": (BACKUP / "metro_c3_pre.vmf").stat().st_size,
                       "sha256": sha(BACKUP / "metro_c3_pre.vmf")},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "elevators": [{"targetname": c["targetname"],
                       "car_bbox": [round(v, 1) for v in c["bbox"]]} for c in cars],
        "car_top_z": -748.0,
        "floor_z": -764.0,
        "step_height": 16.0,
        "band_top_z": -763.0,
        "band_width": 10.0,
        "band_height": 1.0,
        "solidity": "Never Solid (1)",
        "brush_entities": solid_count,
        "solid_count": brush_solids.count("\n\tsolid\n\t{"),
        "expected_solids": 16,
        "yaw": "axis aligned",
        "nav_generate": False,
    }
    if audit["solid_count"] != 16:
        raise RuntimeError(f"新增 solid 数 {audit['solid_count']}，预期 16")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
