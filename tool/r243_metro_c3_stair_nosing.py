# -*- coding: utf-8 -*-
# R243：metro_c3 四部电梯旁 8 组楼梯首级踏步黄色防滑条
#
# 背景与边界：
# - 上一版把黄色带放在电梯 car 外围地面 z=-763，结果被电梯周边阶梯 brush 完全包住，
#   VBSP 报 no visible sides；已回滚，未安装。
# - 本轮改为贴在首级踏步顶面：条顶 = 踏步顶 + 1，条底 = 踏步顶，不会被阶梯埋住。
# - 8 组首级踏步 = 每部电梯 2 组（上下行两跑）；只做首级，避免一次改 96 级。
# - 条宽 4 单位、横向覆盖踏步全宽；只改几何，不改材质贴图、不改电梯、不跑 nav_generate。
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
OUT = ROOT / "reports" / "r243_metro_c3_stair_nosing.json"
BACKUP = Path(r"D:\L4D2_Work\r243_metro_c3_threshold_20261201-063517")
YELLOW = "concrete/street_overlay_parkingstripe"
NODRAW = "TOOLS/TOOLSNODRAW"

# 从 R243 审计中确认的 8 组首级踏步：bbox = minx,maxx,miny,maxy,minz,maxz。
# entry 指从低处上台的方向边：south 在 y_min，north 在 y_max。
FIRST_STEPS = [
    ("e0_west", (-978.1, -858.1, -1424.4, -1398.4, -764.0, -748.1), "south"),
    ("e0_east", (-922.1, -802.1, -1098.4, -1072.4, -764.0, -748.1), "north"),
    ("e1_west", (-2058.3, -1938.3, -3224.4, -3198.4, -764.0, -748.1), "south"),
    ("e1_east", (-2002.3, -1882.3, -2898.4, -2872.4, -764.0, -748.1), "north"),
    ("e2_west", (-2510.8, -2390.8, -1778.6, -1752.6, -764.0, -748.1), "south"),
    ("e2_east", (-2454.8, -2334.8, -1452.6, -1426.6, -764.0, -748.1), "north"),
    ("e3_west", (-93.7, 26.3, 53.9, 79.9, -764.0, -748.1), "south"),
    ("e3_east", (-37.7, 82.3, 379.9, 405.9, -764.0, -748.1), "north"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def make_side(side_id: int, points, material: str, top: bool) -> str:
    """生成轴对齐 brush 面；顶面用黄线材质，其余用 NODRAW。"""
    p1, p2, p3 = points
    uaxis = "[1 0 0 0] 0.25"
    vaxis = "[0 -1 0 0] 0.25" if top else "[0 0 -1 0] 0.25"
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


def make_box(solid_id: int, bb, next_side: list[int]) -> str:
    """六面盒；顶面黄色，其余 NODRAW。"""
    minx, maxx, miny, maxy, minz, maxz = bb
    sides = [
        # 与地图现有 brush 同绕序：p1,p2,p3 使法线朝外；顶面 +Z，底面 -Z。
        ((minx, miny, minz), (maxx, miny, minz), (maxx, maxy, minz), NODRAW, False),
        ((minx, miny, maxz), (maxx, maxy, maxz), (maxx, miny, maxz), YELLOW, True),
        ((minx, miny, minz), (minx, miny, maxz), (maxx, miny, minz), NODRAW, False),
        ((maxx, miny, minz), (maxx, miny, maxz), (maxx, maxy, minz), NODRAW, False),
        ((maxx, maxy, minz), (maxx, maxy, maxz), (minx, maxy, minz), NODRAW, False),
        ((minx, maxy, minz), (minx, maxy, maxz), (minx, miny, minz), NODRAW, False),
    ]
    body = f'\tsolid\n\t{{\n\t\t"id" "{solid_id}"\n'
    for pts, mat, is_top in [((x[0], x[1], x[2]), x[3], x[4]) for x in sides]:
        body += make_side(next_side[0], pts, mat, is_top)
        next_side[0] += 1
    return body + "\t}\n"


def nosing_box(first_bb, entry: str, depth: float = 4.0):
    """在首级踏步的进水边生成 4 单位宽黄色条，顶面比踏步高 1 单位。"""
    minx, maxx, miny, maxy, minz, maxz = first_bb
    if entry == "south":
        y0, y1 = miny, miny + depth
    elif entry == "north":
        y0, y1 = maxy - depth, maxy
    else:
        raise ValueError(entry)
    # 条体 1 单位厚，底面与踏步顶重合，顶面高 1；不会悬空或埋入踏步。
    return (minx, maxx, y0, y1, maxz, maxz + 1.0)


def main() -> int:
    if not BACKUP.exists():
        raise RuntimeError("R243 备份不存在")
    src = VMF.read_text(encoding="utf-8")
    if "r243_elevator_stair_nosing" in src:
        raise RuntimeError("VMF 已存在 R243 防滑条标记，拒绝重复注入")

    ids = [int(x) for x in re.findall(r'"id" "(\d+)"', src)]
    base = max(ids) + 1
    ent_id = base
    solid_next = base + 10000
    next_side = [base + 20000]

    solids = []
    for name, bb, entry in FIRST_STEPS:
        solids.append(make_box(solid_next, nosing_box(bb, entry), next_side))
        solid_next += 1

    block = (
        "entity\n{\n"
        f'\t"id" "{ent_id}"\n'
        '\t"classname" "func_detail"\n'
        '\t"targetname" "r243_elevator_stair_nosing"\n'
        + ''.join(solids)
        + "}\n"
    )

    pos = src.rfind("\ncameras\n{")
    if pos < 0:
        raise RuntimeError("找不到根级 cameras 段")
    VMF.write_text(src[:pos + 1] + block + src[pos + 1:], encoding="utf-8")

    # 回读：8 个 solid、8 个黄色顶面，且没有写入失败。
    check = VMF.read_text(encoding="utf-8")
    section = check[check.find('"r243_elevator_stair_nosing"'):]
    section = section[:section.find("\ncameras\n{")]
    audit = {
        "round": "R243",
        "map": "metro_c3",
        "change": "8 stair first-step yellow nosings at four elevators",
        "backup": str(BACKUP),
        "vmf_before": {"bytes": (BACKUP / "metro_c3_pre.vmf").stat().st_size,
                       "sha256": sha(BACKUP / "metro_c3_pre.vmf")},
        "vmf_after": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "steps": [{"name": n, "bbox": list(b), "entry": e,
                   "nosing": list(nosing_box(b, e))} for n, b, e in FIRST_STEPS],
        "solid_count": section.count("\n\tsolid\n\t{"),
        "yellow_faces": section.count('"material" "concrete/street_overlay_parkingstripe"'),
        "nosing_depth": 4.0,
        "nosing_height": 1.0,
        "entity_class": "func_detail",
        "nav_generate": False,
    }
    if audit["solid_count"] != 8 or audit["yellow_faces"] != 8:
        raise RuntimeError(f"回读异常：solid={audit['solid_count']} yellow={audit['yellow_faces']}")
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
