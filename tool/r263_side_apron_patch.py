# -*- coding: utf-8 -*-
"""R263：maze_alone 低区 z0 东侧钢制侧坡入口。

背景（R261 未闭环）：
- 主钢坡 solid 6173 在 x2110..2174 / y1528..1810 / z0..192；
- 低区东侧地面 x2184..2560 / y1536..2304 在 z0，南侧被 solid 6162
  （y1504..1536，z0..96）整面挡住；
- BOT 从 (2260,1600,1) 出发只能在坡体东侧 (2190,1636,0) 卡住，主坡
  底部没有可从低区进入的物理口。

本脚本只做一件几何事：
- 在 solid 6173 东侧新增一条连续钢制侧坡 2174..2240 / 1536..1638，
  顶面从 y1536/z1 线性升到 y1638/z80.6，正好接上主坡同高位置；
- 删除挡在汇合口的一根栏杆柱 solid 6050（x2172..2178 / y1634..1642 /
  z75..147），让 BOT 能从侧坡顶部横移到主坡；
- 不删除/移动其它栏杆、不拆混凝土墙、不改实体、不碰正式 BSP/NAV。

安全：
- 先备份 VMF/BSP/NAV 与游戏副本到 D 盘；
- 删除前逐项校验 solid ID 与 bbox；插入后校验新坡 bbox、材质、唯一 ID；
- 代码带中文注释，不做整图 srctools 导出，避免 R254 的坐标范围错误。
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
NAV_PATH = ROOT / "maps" / "maze_alone.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
OUT = ROOT / "reports" / "r263_side_apron_patch.json"

SOLID_RE = re.compile(r"(?ms)^\tsolid\n\t\{\n(.*?)^\t\}\n")
SOLID_ID_RE = re.compile(r'^\t\t"id"\s+"(\d+)"', re.M)
SIDE_ID_RE = re.compile(r'^\t\t\t"id"\s+"(\d+)"', re.M)
PLANE_RE = re.compile(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"')
MAT_RE = re.compile(r'"material"\s+"([^"]+)"')

# 主坡与栏杆柱的验证值（来自 R261 正式 BSP/VMF 审计）。
RAMP_ID = 6173
RAMP_BBOX = [2110.0, 1528.0, 0.0, 2174.0, 1810.0, 192.0]
POST_ID = 6050
POST_BBOX = [2172.0, 1634.0, 75.0, 2178.0, 1642.0, 147.0]

# 侧坡：东侧入口，南端低、北端高，北端精确接主坡 y1638 的顶面。
X0, X1 = 2174.0, 2240.0
Y0, Y1 = 1536.0, 1638.0
Z0 = 0.0
ZS = 1.0
# 主坡顶面公式：z = 1 + 191*(y-1528)/264；在 y1638 为 80.58。
Z1 = 1.0 + 191.0 * (Y1 - 1528.0) / 264.0
MATERIAL = "metal/metalfloor001a"


def hx(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bbox_of(block: str) -> list[float] | None:
    """从所有 plane 的三个点取轴对齐包围盒；仅用于轴对齐主坡/栏杆柱。"""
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
    """输出一个 VMF side；点序沿用 R261 已验证的 box_solid/ramp 绕序。"""
    return "\n".join([
        "\t\tside",
        "\t\t{",
        f'\t\t\t"id" "{side_id}"',
        f'\t\t\t"plane" "({p1[0]:.0f} {p1[1]:.0f} {p1[2]:.3f}) ({p2[0]:.0f} {p2[1]:.0f} {p2[2]:.3f}) ({p3[0]:.0f} {p3[1]:.0f} {p3[2]:.3f})"',
        f'\t\t\t"material" "{MATERIAL}"',
        f'\t\t\t"uaxis" "{uaxis} 0.25"',
        f'\t\t\t"vaxis" "{vaxis} 0.25"',
        '\t\t\t"rotation" "0"',
        '\t\t\t"lightmapscale" "16"',
        '\t\t\t"smoothing_groups" "0"',
        "\t\t}",
    ])


def apron_solid(solid_id: int, side_base: int) -> str:
    """生成 6 面楔形侧坡：顶斜面、底、南、北、东、西。"""
    sides = [
        # 顶斜面：北端高 z1、南端低 zs，x 方向不倾斜。
        side(side_base + 0, (X0, Y1, Z1), (X1, Y1, Z1), (X1, Y0, ZS), "[1 0 0 0]", "[0 -1 0 0]"),
        # 底面：z0。
        side(side_base + 1, (X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), "[1 0 0 0]", "[0 -1 0 0]"),
        # 北立面：y1，从 z0 到 z1。
        side(side_base + 2, (X0, Y1, Z0), (X1, Y1, Z0), (X1, Y1, Z1), "[1 0 0 0]", "[0 0 -1 0]"),
        # 南立面：y0，从 z0 到 zs（1 单位，低区可上踏）。
        side(side_base + 3, (X1, Y0, Z0), (X0, Y0, Z0), (X0, Y0, ZS), "[1 0 0 0]", "[0 0 -1 0]"),
        # 东侧面 x1：垂直面，顶边随 y 变化，由顶/底/南北面裁剪。
        side(side_base + 4, (X1, Y1, Z0), (X1, Y0, Z0), (X1, Y0, ZS), "[0 1 0 0]", "[0 0 -1 0]"),
        # 西侧面 x0：贴主坡东面，同为垂直面。
        side(side_base + 5, (X0, Y1, Z1), (X0, Y0, ZS), (X0, Y0, Z0), "[0 1 0 0]", "[0 0 -1 0]"),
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
    """执行备份、删除栏杆柱、插入侧坡并做文本级校验。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r263_maze_side_apron_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    for p, name in ((VMF_PATH, "maze_alone_pre_apron.vmf"), (BSP_PATH, "maze_alone_pre_apron.bsp"),
                    (NAV_PATH, "maze_alone_pre_apron.nav"),
                    (GAME / "maze_alone.bsp", "game_pre_apron.bsp"),
                    (GAME / "maze_alone.nav", "game_pre_apron.nav")):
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

    # 改前校验：主坡与栏杆柱必须与 R261 记录一致，否则拒绝写。
    if RAMP_ID not in solids:
        raise RuntimeError(f"找不到主坡 solid {RAMP_ID}")
    ramp = solids[RAMP_ID]
    if ramp["bbox"] is None or any(abs(a - b) > 0.01 for a, b in zip(ramp["bbox"], RAMP_BBOX)):
        raise RuntimeError(f"主坡 bbox 不匹配：{ramp['bbox']} != {RAMP_BBOX}")
    if MATERIAL not in ramp["materials"]:
        raise RuntimeError(f"主坡材质不匹配：{ramp['materials']}")
    if POST_ID not in solids:
        raise RuntimeError(f"找不到待拆栏杆柱 solid {POST_ID}")
    post = solids[POST_ID]
    if post["bbox"] is None or any(abs(a - b) > 0.01 for a, b in zip(post["bbox"], POST_BBOX)):
        raise RuntimeError(f"栏杆柱 bbox 不匹配：{post['bbox']} != {POST_BBOX}")

    all_ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', text)]
    max_solid = max(int(SOLID_ID_RE.search(m.group(1)).group(1)) for m in matches if SOLID_ID_RE.search(m.group(1)))
    max_side = max(int(x) for x in SIDE_ID_RE.findall(text))
    new_solid = max_solid + 10
    new_side = max_side + 10
    if new_solid in all_ids or new_side in all_ids:
        raise RuntimeError("新 ID 与现有 ID 冲突")

    # 删除栏杆柱 6050，保留其它文本原样。
    post_match = post["match"]
    new_text = text[:post_match.start()] + text[post_match.end():]

    # 插入侧坡：按行做花括号配对，定位 world 块结束行，避免插到 viewsettings。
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
    new_text = "".join(lines[:insert_idx]) + "\n" + apron_solid(new_solid, new_side) + "".join(lines[insert_idx:])
    VMF_PATH.write_text(new_text, encoding="utf-8")

    # 写后复核：栏杆柱消失、新坡唯一、bbox/材质正确。
    check_text = VMF_PATH.read_text(encoding="utf-8")
    check_matches = list(SOLID_RE.finditer(check_text))
    check_ids = [int(SOLID_ID_RE.search(m.group(1)).group(1)) for m in check_matches]
    if POST_ID in check_ids:
        raise RuntimeError("栏杆柱 6050 删除失败")
    duplicates = sorted({x for x in check_ids if check_ids.count(x) > 1})
    if duplicates:
        raise RuntimeError(f"重复 solid id：{duplicates}")
    apron_match = next(m for m in check_matches if int(SOLID_ID_RE.search(m.group(1)).group(1)) == new_solid)
    apron_bbox = bbox_of(apron_match.group(1))
    apron_mats = sorted(set(MAT_RE.findall(apron_match.group(1))))
    expected_bbox = [X0, Y0, Z0, X1, Y1, round(Z1, 2)]
    if apron_bbox is None or any(abs(a - b) > 0.05 for a, b in zip(apron_bbox, expected_bbox)):
        raise RuntimeError(f"新侧坡 bbox 不匹配：{apron_bbox} != {expected_bbox}")
    if MATERIAL not in apron_mats:
        raise RuntimeError(f"新侧坡材质不匹配：{apron_mats}")

    result = {
        "vmf": str(VMF_PATH),
        "backup": str(backup),
        "solids_before": len(matches),
        "solids_after": len(check_matches),
        "removed_post": POST_ID,
        "new_solid": new_solid,
        "new_side_base": new_side,
        "apron_bbox": [round(v, 2) for v in apron_bbox],
        "apron_material": MATERIAL,
        "apron_slope_deg": round(math.degrees(math.atan2(Z1 - ZS, Y1 - Y0)), 2),
        "apron_join_z": round(Z1, 2),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": hx(VMF_PATH),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if apron_bbox and not duplicates and POST_ID not in check_ids else 1


if __name__ == "__main__":
    raise SystemExit(main())
