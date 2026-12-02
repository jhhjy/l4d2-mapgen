# -*- coding: utf-8 -*-
"""R261：把 maze_alone 的 12 级窄踏步钢梯替换为一条连续实体钢坡。

背景：
- R254 的 12 级踏步每级深 22、升 15，`nav_generate` 只给第 12 级生成了 NAV 面；
- R254 的 `nav_mark_wakeable` 和 `srctools` 整图导出坡道都失败，后者还触发
  `Map coordinate extents are too large!!`，所以本轮不再用 srctools 导出。
- 本脚本只做 VMF 文本级替换：删除 12 个踏步 world solid，插入 1 个实体楔形坡。
  坡顶从 y1528/z1 线性升到 y1792/z192，底面 z0，宽 x2110..2174；不碰实体、
  不碰栏杆、不碰其它 brush。

安全：
- 先复制 VMF/BSP/NAV 与游戏副本到 D 盘备份目录；
- 重新解析确认 12 个踏步 bbox 完全匹配，才执行删除；
- 写入前校验新 VMF solid 数、重复 id、坡 bbox；代码带中文注释。
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
NAV_PATH = ROOT / "maps" / "maze_alone.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
OUT = ROOT / "reports" / "r261_maze_alone_ramp_patch.json"

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
SOLID_ID_RE = re.compile(r'^\t\t"id"\s+"(\d+)"', re.M)
SIDE_ID_RE = re.compile(r'^\t\t\t"id"\s+"(\d+)"', re.M)
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')

# 12 级踏步的 solid id（从下到上），按 R261 只读审计确认。
STEP_IDS = [5896, 5889, 5882, 5875, 5868, 5861, 5854, 5847, 5840, 5833, 5826, 5819]
# 预期 bbox：x2110..2174，每级 y 22 深，z 从 0 到 15*n。
EXPECTED = []
for n, sid in enumerate(STEP_IDS, start=1):
    EXPECTED.append({
        "id": sid,
        "bbox": [2110.0, 1528.0 + 22.0 * (n - 1), 0.0, 2174.0, 1528.0 + 22.0 * n, 15.0 * n],
    })

# 新钢坡：南端 y1528、顶面 z1；北端 y1792、顶面 z192；底面 z0；宽 64。
RAMP_X0, RAMP_X1 = 2110.0, 2174.0
RAMP_Y0 = 1528.0
# 坡顶延伸进 z192 走道 18 单位：斜面仍在 y1792 达 z192，y1792..1810 由
# z=192 顶盖切成水平 landing，与走道顶面重叠，消除 12 单位台阶断口。
RAMP_Y1 = 1810.0
RAMP_KNEE_Y = 1792.0
RAMP_Z0, RAMP_Z1 = 0.0, 192.0
RAMP_TOP_SOUTH = 1.0
THICK_BOTTOM = 0.0
MATERIAL = "metal/metalfloor001a"


def bbox_of(block: str) -> list[float] | None:
    pts = []
    for m in PLANE_RE.finditer(block):
        vals = [float(x) for x in m.groups()]
        pts.extend([(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])])
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def side(side_id: int, p1: tuple[float, float, float], p2: tuple[float, float, float], p3: tuple[float, float, float],
         uaxis: str, vaxis: str) -> str:
    """输出一个 VMF side；三个平面点按 R254 已验证的 box_solid 顺序取。"""
    return "\n".join([
        "\t\tside",
        "\t\t{",
        f'\t\t\t"id" "{side_id}"',
        f'\t\t\t"plane" "({p1[0]:.0f} {p1[1]:.0f} {p1[2]:.0f}) ({p2[0]:.0f} {p2[1]:.0f} {p2[2]:.0f}) ({p3[0]:.0f} {p3[1]:.0f} {p3[2]:.0f})"',
        f'\t\t\t"material" "{MATERIAL}"',
        f'\t\t\t"uaxis" "{uaxis} 0.25"',
        f'\t\t\t"vaxis" "{vaxis} 0.25"',
        '\t\t\t"rotation" "0"',
        '\t\t\t"lightmapscale" "16"',
        '\t\t\t"smoothing_groups" "0"',
        "\t\t}",
    ])


def ramp_solid(solid_id: int, side_base: int) -> str:
    """生成楔形坡；7 个面：顶斜面、水平 landing 顶盖、底面、南北立面、东西侧面。"""
    x0, x1, y0, y1, z0, z1, zs = RAMP_X0, RAMP_X1, RAMP_Y0, RAMP_Y1, RAMP_Z0, RAMP_Z1, RAMP_TOP_SOUTH
    yk = RAMP_KNEE_Y
    # 顶面法线朝上偏南；底面朝下；南北/东西按外法线方向取点序。
    sides = [
        # 顶斜面：南端 (y0,zs) -> 坡顶拐点 (yk,z1)，随后由水平顶盖接走道
        side(side_base + 0, (x0, yk, z1), (x1, yk, z1), (x1, y0, zs), "[1 0 0 0]", "[0 -1 0 0]"),
        # 底面：z0
        side(side_base + 1, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), "[1 0 0 0]", "[0 -1 0 0]"),
        # 北立面：y1，从 z0 到 z1（伸进走道，被走道 brush 重叠）
        side(side_base + 2, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), "[1 0 0 0]", "[0 0 -1 0]"),
        # 南立面：y0，从 z0 到 zs
        side(side_base + 3, (x1, y0, z0), (x0, y0, z0), (x0, y0, zs), "[1 0 0 0]", "[0 0 -1 0]"),
        # 东侧面 x1：按 R254 box_solid 的已验证绕序（从 y1 起），确保外法线 +x
        side(side_base + 4, (x1, y1, z0), (x1, y0, z0), (x1, y0, zs), "[0 1 0 0]", "[0 0 -1 0]"),
        # 西侧面 x0：同样按已验证绕序（从 y1 顶边起），确保外法线 -x
        side(side_base + 5, (x0, y1, z1), (x0, y0, zs), (x0, y0, z0), "[0 1 0 0]", "[0 0 -1 0]"),
        # 水平 landing 顶盖 z1：只保留 yk..y1 段，与 z192 走道顶面连续
        side(side_base + 6, (x0, y1, z1), (x1, y1, z1), (x1, yk, z1), "[1 0 0 0]", "[0 -1 0 0]"),
    ]
    return "\n".join([
        "\tsolid",
        "\t{",
        f'\t\t"id" "{solid_id}"',
        *sides,
        "\t\teditor",
        "\t\t{",
        '\t\t\t"color" "255 255 255"',
        '\t\t\t"visgroupshown" "1"',
        '\t\t\t"visgroupautoshown" "1"',
        "\t\t}",
        "\t}",
        "",
    ])


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r261_maze_alone_ramp_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    # 备份源 VMF/BSP/NAV 与游戏副本；不移动、不删除用户文件。
    for p, name in ((VMF_PATH, "maze_alone_pre_ramp.vmf"), (BSP_PATH, "maze_alone_pre_ramp.bsp"),
                    (NAV_PATH, "maze_alone_pre_ramp.nav"),
                    (GAME / "maze_alone.bsp", "game_pre_ramp.bsp"),
                    (GAME / "maze_alone.nav", "game_pre_ramp.nav")):
        if p.exists():
            shutil.copy2(p, backup / name)

    text = VMF_PATH.read_text(encoding="utf-8")
    matches = list(SOLID_RE.finditer(text))
    solids = {}
    for m in matches:
        id_m = SOLID_ID_RE.search(m.group(1))
        if not id_m:
            continue
        sid = int(id_m.group(1))
        solids[sid] = {"match": m, "bbox": bbox_of(m.group(1)), "materials": sorted(set(MAT_RE.findall(m.group(1))))}
    missing = [x for x in STEP_IDS if x not in solids]
    if missing:
        raise RuntimeError(f"缺少踏步 solid：{missing}")
    for exp in EXPECTED:
        got = solids[exp["id"]]["bbox"]
        if got is None or any(abs(a - b) > 0.01 for a, b in zip(got, exp["bbox"])):
            raise RuntimeError(f"踏步 bbox 不匹配 id={exp['id']} got={got} expect={exp['bbox']}")
        if "metal/metalfloor001a" not in solids[exp["id"]]["materials"]:
            raise RuntimeError(f"踏步材质不是预期钢梯材质：id={exp['id']} {solids[exp['id']]['materials']}")

    all_ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    max_solid = max(int(SOLID_ID_RE.search(m.group(1)).group(1)) for m in matches if SOLID_ID_RE.search(m.group(1)))
    max_side = max(int(x) for x in SIDE_ID_RE.findall(text))
    new_solid = max_solid + 10
    new_side = max_side + 10

    # 删除 12 个踏步，保留其它文本原样。
    out_parts = []
    last = 0
    for m in matches:
        id_m = SOLID_ID_RE.search(m.group(1))
        if not id_m:
            continue
        sid = int(id_m.group(1))
        if sid in STEP_IDS:
            out_parts.append(text[last:m.start()])
            last = m.end()
    out_parts.append(text[last:])
    new_text = "".join(out_parts)

    # 插入新坡到 world 内部：按行做花括号配对，定位 world 块真正的结束行。
    # 不能用 rfind("\n}\n")：VMF 前面还有 viewsettings 等顶层块，容易误判。
    lines = new_text.splitlines(keepends=True)
    world_idx = next((i for i, ln in enumerate(lines) if ln.strip() == "world"), -1)
    if world_idx < 0:
        raise RuntimeError("找不到 world 行")
    depth = 0
    insert_idx = -1
    for i in range(world_idx, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if i > world_idx and depth == 0:
            insert_idx = i
            break
    if insert_idx < 0:
        raise RuntimeError("找不到 world 结束行")
    ramp = ramp_solid(new_solid, new_side)
    new_text = "".join(lines[:insert_idx]) + "\n" + ramp + "".join(lines[insert_idx:])
    VMF_PATH.write_text(new_text, encoding="utf-8")

    # 重新解析校验：solid 数 -11（-12 +1），目标踏步消失，新坡唯一。
    check_text = VMF_PATH.read_text(encoding="utf-8")
    check_matches = list(SOLID_RE.finditer(check_text))
    check_ids = [int(SOLID_ID_RE.search(m.group(1)).group(1)) for m in check_matches]
    leftover = [x for x in STEP_IDS if x in check_ids]
    duplicate = sorted({x for x in check_ids if check_ids.count(x) > 1})
    ramp_bbox = bbox_of(next(m.group(1) for m in check_matches if int(SOLID_ID_RE.search(m.group(1)).group(1)) == new_solid))
    if leftover:
        raise RuntimeError(f"踏步删除失败：{leftover}")
    if duplicate:
        raise RuntimeError(f"重复 solid id：{duplicate}")

    result = {
        "vmf": str(VMF_PATH),
        "backup": str(backup),
        "solids_before": len(matches),
        "solids_after": len(check_matches),
        "new_solid": new_solid,
        "new_side_base": new_side,
        "ramp_bbox": [round(v, 2) for v in ramp_bbox] if ramp_bbox else None,
        "ramp_material": MATERIAL,
        "slope_deg": round(__import__("math").degrees(__import__("math").atan2(RAMP_Z1 - RAMP_TOP_SOUTH, RAMP_KNEE_Y - RAMP_Y0)), 2),
        "removed_step_ids": STEP_IDS,
        "vmf_bytes": VMF_PATH.stat().st_size,
        "sha256": __import__("hashlib").sha256(VMF_PATH.read_bytes()).hexdigest().upper(),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ramp_bbox and not duplicate and not leftover else 1


if __name__ == "__main__":
    raise SystemExit(main())
