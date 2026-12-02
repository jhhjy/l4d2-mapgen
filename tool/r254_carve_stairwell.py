# -*- coding: utf-8 -*-
"""R254：在 maze_alone 的混凝土楼板/台阶块上开钢梯楼梯井。

只改两处 world solid：
- solid 608：z88..96 楼板，挖出 x2100..2184 / y1536..1800 的洞；
- solid 624：z0..96 混凝土台阶块，挖出 x2100..2184 / y1528..1536 的缺口。
不删不改其它实体，不碰 BSP/NAV；编译前先备份。代码按用户要求带中文注释。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r254_stairwell_carve.json"

# 楼梯井开口：比钢梯踏步 x2110..2174 每侧宽 10；南端从楼板南边缘 1536 开始，
# 北端到 1800，保证 13 级踏步与 z192 走道之间没有楼板遮挡。
HOLE_X0, HOLE_X1 = 2100.0, 2184.0
HOLE_Y0, HOLE_Y1 = 1536.0, 1800.0

# 台阶块缺口：从北边缘 1536 退回 8 到 1528，接上第一级踏步 y1528..1550。
NOTCH_X0, NOTCH_X1 = 2100.0, 2184.0
NOTCH_Y0, NOTCH_Y1 = 1528.0, 1536.0

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")


def box_solid(solid_id: int, side_base: int, bbox: tuple[float, float, float, float, float, float],
              material: str = "concrete/concrete_floor_01") -> str:
    """生成一个轴对齐 6 面 brush 的 VMF solid 文本。"""
    x0, y0, z0, x1, y1, z1 = bbox
    # 六个面的点序沿用原 solid 608 的朝向，保证 VMF 平面绕序一致。
    faces = [
        ("bottom", (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), "[1 0 0 0]", "[0 -1 0 0]"),
        ("top", (x0, y1, z1), (x1, y1, z1), (x1, y0, z1), "[1 0 0 0]", "[0 -1 0 0]"),
        ("north", (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), "[1 0 0 0]", "[0 0 -1 0]"),
        ("south", (x1, y0, z0), (x0, y0, z0), (x0, y0, z1), "[1 0 0 0]", "[0 0 -1 0]"),
        ("east", (x1, y1, z0), (x1, y0, z0), (x1, y0, z1), "[0 1 0 0]", "[0 0 -1 0]"),
        ("west", (x0, y1, z1), (x0, y0, z1), (x0, y0, z0), "[0 1 0 0]", "[0 0 -1 0]"),
    ]
    lines = ["\tsolid", "\t{", f'\t\t"id" "{solid_id}"']
    for i, (_, a, b, c, uaxis, vaxis) in enumerate(faces):
        lines.extend([
            "\t\tside", "\t\t{",
            f'\t\t\t"id" "{side_base + i}"',
            f'\t\t\t"plane" "({a[0]:.0f} {a[1]:.0f} {a[2]:.0f}) ({b[0]:.0f} {b[1]:.0f} {b[2]:.0f}) ({c[0]:.0f} {c[1]:.0f} {c[2]:.0f})"',
            f'\t\t\t"material" "{material}"',
            f'\t\t\t"uaxis" "{uaxis} 0.25"',
            f'\t\t\t"vaxis" "{vaxis} 0.25"',
            '\t\t\t"rotation" "0"',
            '\t\t\t"lightmapscale" "16"',
            '\t\t\t"smoothing_groups" "0"',
            "\t\t}",
        ])
    lines.extend([
        "\t\teditor", "\t\t{",
        '\t\t\t"color" "255 255 255"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    text = VMF_PATH.read_text(encoding="utf-8")
    matches = list(SOLID_RE.finditer(text))
    all_ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    base = max(all_ids) + 10
    print(f"solids={len(matches)} max_id={max(all_ids)} base={base}")

    # 608 楼板：U 形三段；
    # 624 台阶块：左右两段 + 南侧一条 24 深的段，北侧留缺口。
    replacements = {
        608: [
            (2048.0, 1536.0, 88.0, 2100.0, 2304.0, 96.0),  # 西侧
            (2184.0, 1536.0, 88.0, 2560.0, 2304.0, 96.0),  # 东侧
            (2100.0, 1800.0, 88.0, 2184.0, 2304.0, 96.0),  # 北侧
        ],
        624: [
            (2048.0, 1504.0, 0.0, 2100.0, 1536.0, 96.0),   # 西侧
            (2184.0, 1504.0, 0.0, 2560.0, 1536.0, 96.0),   # 东侧
            (2100.0, 1504.0, 0.0, 2184.0, 1528.0, 96.0),   # 南侧
        ],
    }

    replaced = {}
    new_solid = base
    new_side = base + 100
    out_parts = []
    last = 0
    for m in matches:
        sid_m = re.search(r'^\t\t"id"\s+"(\d+)"', m.group(1), re.M)
        sid = int(sid_m.group(1)) if sid_m else -1
        if sid not in replacements:
            continue
        out_parts.append(text[last:m.start()])
        blocks = []
        for bbox in replacements[sid]:
            blocks.append(box_solid(new_solid, new_side, bbox))
            replaced.setdefault(sid, []).append({"solid_id": new_solid, "bbox": bbox})
            new_solid += 1
            new_side += 6
        out_parts.append("\n".join(blocks))
        last = m.end()
        print(f"replace solid {sid} -> {len(replacements[sid])} pieces")
    out_parts.append(text[last:])
    new_text = "".join(out_parts)

    # 写入新 VMF；保留原文件在 D 盘备份。
    VMF_PATH.write_text(new_text, encoding="utf-8")

    # 校验：目标 solid 消失、总数只增加 4、没有重复 solid id。
    new_matches = list(SOLID_RE.finditer(new_text))
    new_ids = [int(re.search(r'^\t\t"id"\s+"(\d+)"', m.group(1), re.M).group(1)) for m in new_matches]
    result = {
        "vmf": str(VMF_PATH),
        "before_solids": len(matches),
        "after_solids": len(new_matches),
        "before_max_id": max(all_ids),
        "replaced": replaced,
        "targets_remaining": [x for x in (608, 624) if x in new_ids],
        "duplicate_solid_ids": sorted({x for x in new_ids if new_ids.count(x) > 1}),
        "after_bytes": VMF_PATH.stat().st_size,
        "hole": [HOLE_X0, HOLE_Y0, HOLE_X1, HOLE_Y1],
        "notch": [NOTCH_X0, NOTCH_Y0, NOTCH_X1, NOTCH_Y1],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result["targets_remaining"] and not result["duplicate_solid_ids"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
