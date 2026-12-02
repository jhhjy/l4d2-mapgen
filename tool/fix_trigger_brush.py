# -*- coding: utf-8 -*-
"""
给 L4D2 的 VMF 里所有"裸 trigger_once"补 brush 体积。

背景：coord2map 生成的 trigger_once 只写了 classname/origin/angles，没有 solid 块，
vbsp 编译时引擎报 `Inserted trigger_once with no model`，运行时玩家踩不到。
这类实体本身多半没有 OnStartTouch（占位用），但报错会淹没真正的日志信息，
且一旦以后给它加 connections 就会变成"永远触发不了"的地雷，所以统一补体积。

尺寸：以 origin 为中心 ±160（x/y），z 从 origin-8 到 origin+120（高 128），
材质 TOOLS/TOOLSTRIGGER，与文件里已有的 panic 触发器保持同一套六面写法。
幂等：已经有 solid 的实体原样跳过，重复跑不会重复插。

用法：
    python fix_trigger_brush.py <vmf 路径> [--dry-run]
"""

import os
import shutil
import sys

DEFAULT_VMF = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf"
BASE_ID_START = 100001
HALF = 160.0
Z_LO = 8.0
Z_HI = 120.0


def side_text(sid, plane, uax, vax):
    return (
        '\t\tside\n'
        '\t\t{\n'
        f'\t\t\t"id" "{sid}"\n'
        f'\t\t\t"plane" "{plane}"\n'
        '\t\t\t"material" "TOOLS/TOOLSTRIGGER"\n'
        f'\t\t\t"uaxis" "{uax} 0.25"\n'
        f'\t\t\t"vaxis" "{vax} 0.25"\n'
        '\t\t\t"rotation" "0"\n'
        '\t\t\t"lightmapscale" "32"\n'
        '\t\t\t"smoothing_groups" "0"\n'
        '\t\t}'
    )


def solid_lines(base_id, x, y, z):
    x1, x2 = x - HALF, x + HALF
    y1, y2 = y - HALF, y + HALF
    z1, z2 = z - Z_LO, z + Z_HI

    faces = [
        (f"({x1} {y1} {z1}) ({x2} {y1} {z1}) ({x2} {y2} {z1})", "[1 0 0 0]", "[0 -1 0 0]"),
        (f"({x1} {y1} {z1}) ({x1} {y1} {z2}) ({x2} {y1} {z1})", "[1 0 0 0]", "[0 0 1 0]"),
        (f"({x2} {y1} {z1}) ({x2} {y1} {z2}) ({x2} {y2} {z1})", "[0 1 0 0]", "[0 0 1 0]"),
        (f"({x2} {y2} {z1}) ({x2} {y2} {z2}) ({x1} {y2} {z1})", "[-1 0 0 0]", "[0 0 1 0]"),
        (f"({x1} {y2} {z1}) ({x1} {y2} {z2}) ({x1} {y1} {z1})", "[0 -1 0 0]", "[0 0 1 0]"),
        (f"({x1} {y1} {z2}) ({x2} {y2} {z2}) ({x2} {y1} {z2})", "[1 0 0 0]", "[0 1 0 0]"),
    ]

    out = ["\tsolid", "\t{", f'\t\t"id" "{base_id}"']
    for idx, (plane, uax, vax) in enumerate(faces):
        out.append(side_text(base_id + 1 + idx, plane, uax, vax))
    out.append("\t}")
    return out


def find_entity_blocks(lines):
    """返回 [(entity 起始行, 结束 } 行)]，按出现顺序。"""
    blocks = []
    i = 0
    n = len(lines)
    while i < n:
        if lines[i].strip() == "entity":
            j = i + 1
            depth = 0
            while j < n:
                s = lines[j].strip()
                if s == "{":
                    depth += 1
                elif s == "}":
                    depth -= 1
                    if depth <= 0:
                        break
                j += 1
            blocks.append((i, j))
            i = j + 1
        else:
            i += 1
    return blocks


def entity_key(lines, start, end, key):
    for k in range(start, end + 1):
        s = lines[k].strip()
        if s.startswith('"' + key + '"'):
            parts = s.split('"')
            if len(parts) >= 4:
                return parts[3].strip()
    return None


def entity_origin(lines, start, end):
    raw = entity_key(lines, start, end, "origin")
    if raw is None:
        return None
    parts = raw.split()
    if len(parts) == 3:
        try:
            return float(parts[0]), float(parts[1]), float(parts[2])
        except ValueError:
            return None
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    vmf = args[0] if args else DEFAULT_VMF

    if not os.path.exists(vmf):
        print(f"找不到: {vmf}")
        return 2

    with open(vmf, "r", encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")

    blocks = find_entity_blocks(lines)
    print(f"{os.path.basename(vmf)}: entity blocks = {len(blocks)}")

    inserts = []
    base_id = BASE_ID_START
    for start, end in blocks:
        cls = entity_key(lines, start, end, "classname")
        if cls != "trigger_once":
            continue
        eid = entity_key(lines, start, end, "id")
        has_solid = any(lines[k].strip() == "solid" for k in range(start, end))
        if has_solid:
            print(f"  id={eid}: 已有 solid，跳过")
            continue
        org = entity_origin(lines, start, end)
        if org is None:
            print(f"  id={eid}: 没有 origin，跳过")
            continue
        inserts.append((end, eid, solid_lines(base_id, org[0], org[1], org[2])))
        print(f"  id={eid}: origin={org} -> 插入 solid id={base_id}")
        base_id += 10

    if not inserts:
        print("没有需要修改的实体。")
        return 0

    for pos, eid, sl in sorted(inserts, key=lambda t: t[0], reverse=True):
        lines[pos:pos] = sl

    if dry:
        print("dry-run：未写盘。")
        return 0

    bak = vmf + ".bak-triggerfix"
    if not os.path.exists(bak):
        shutil.copy2(vmf, bak)
        print(f"备份: {bak}")

    with open(vmf, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"已写回: {vmf}  ({os.path.getsize(vmf):,} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
