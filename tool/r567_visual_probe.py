# -*- coding: utf-8 -*-
# R567-b11 视觉家族 / 屋顶形态探针（仓库内实现，替代已丢失的 D:\L4D2_Work\_r526\pending\_visual_probe.py）
# 用途：gate.ps1 的 B① 材质家族覆盖 + B② 屋顶形态两项判据；纯只读解析 VMF，不改图。
# 实现说明：只用 Python 标准库（re/math/json），不依赖 srctools/PIL —— 因为 gate.ps1 调的是 PATH 上的
#   `python`（本机实测为 3.13，无 srctools；装了 srctools 的 3.12 不在 PATH）。
#   【R619-M8 修正】旧版用 `side\s*\{([^{}]*)\}` 只认扁平 side，凡带嵌套 `dispinfo { ... }` 的位移地形面
#   全部被正则跳过，海岛 1218 块真实地形（coast_*）在家族/材质统计里等于不存在。现改为按花括号配平
#   逐个切出完整 side 块（含 dispinfo 子块），material 与 plane 键都在 side 顶层，照常提取。
#   B① 家族：按材质名关键字把实际用于面的材质归入 6 个家族（同一家族 ≥2 个不同材质变体才算 ok），
#       ok_count >= 5 判 PASS（阈值在 gate.ps1 $THRESH.family_min，未改）。
#       家族表（R567-b11 口径，写死可复核）：
#         glass    : window_ | glass/ | shop_glass
#         metal    : metal_panel | frame_alu | door_steel | /roof$ | metal_roof | shopfront
#         ground   : ground_
#         facade   : facade_ | tower_facade | brick | wall_interior | tile/urban_tilewall | tile/yellow
#         interior : wall_interior | ceiling_tile | floor_terrazzo | door_steel | metal_panel | frame_alu
#         structure: ^concrete/ | ^metal/ | roof | ^wood/ | farm_rut
#   B② 屋顶形态：取材质名含 roof / shingle 的面，斜坡面 = 0.02 < |nz| < 0.985；
#       ridge_dirs = 坡面法线水平方位按"轴向"分类（az mod 180 ∈ [0,45)∪[135,180) → x 轴，否则 y 轴）后的不同轴数；
#       slope_bands = 坡度 asin(|nz|) 按 5° 分箱后的不同箱数；
#       roof_materials = 参与斜坡面的不同屋顶材质名数量；
#       gate 判据 ridge_dirs>=2 且 slope_bands>=2 且 roof_materials>=3。
# 输出 JSON：{"family":{"ok":[...],"ok_count":N,"detail":{fam:[mats]}}, "roof":{...}}
from __future__ import annotations

import collections
import json
import math
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

# 家族名 -> 匹配材质名（小写）的正则；一个材质可归多个家族（如实统计变体种类）
FAMILY_RULES = {
    # 【R619-M8】lighthouse_glass 为自研 1024² 真灯室玻璃，归入 glass 家族第二变体
    "glass": re.compile(r"window_|glass/|shop_glass|lighthouse_glass"),
    # 【R619-M8】lighthouse_metal 为镀锌钢（平台/塔帽/栏杆），归入 metal 家族
    "metal": re.compile(r"metal_panel|frame_alu|door_steel|/roof$|metal_roof|shopfront|lighthouse_metal"),
    # 【R619-M8】coast_* 为自研海岛地表/海床/悬崖材质；ground 家族补齐海岛地表命名
    "ground": re.compile(r"ground_|^coord2map/coast_"),
    "facade": re.compile(r"facade_|tower_facade|brick|wall_interior|tile/urban_tilewall|tile/yellow"),
    "interior": re.compile(r"wall_interior|ceiling_tile|floor_terrazzo|door_steel|metal_panel|frame_alu"),
    # 【R619-M8】dock_wood 为自研海岛栈桥/安全屋木板，归入 structure 家族（与官方 /wood/ 同类）
    "structure": re.compile(r"^concrete/|^metal/|roof|^wood/|farm_rut|dock_wood"),
}
ROOF_RX = re.compile(r"roof|shingle")
SIDE_OPEN_RX = re.compile(r"(?<![\w])side\s*\{")               # side 块起点（后接配平扫描，兼容 dispinfo 嵌套）
PLANE_RX = re.compile(r'"plane"\s+"([^"]+)"')
MAT_RX = re.compile(r'"material"\s+"([^"]+)"')
PT_RX = re.compile(r"\(\s*([-0-9.eE]+)\s+([-0-9.eE]+)\s+([-0-9.eE]+)\s*\)")


def iter_side_blocks(text: str):
    """逐个产出完整的 side 块内部文本；按花括号配平，保留嵌套的 dispinfo 子块。"""
    for m in SIDE_OPEN_RX.finditer(text):
        start = m.end() - 1                 # 指向 side 的 '{'
        depth = 0
        i = start
        n = len(text)
        while i < n:
            ch = text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    yield text[start + 1:i]
                    break
            i += 1


def side_normal(plane_str: str):
    """由 plane 的三个点算单位法线（三点共线返回 None）。"""
    pts = [(float(a), float(b), float(c)) for a, b, c in PT_RX.findall(plane_str)]
    if len(pts) < 3:
        return None
    p1, p2, p3 = pts[:3]
    ux, uy, uz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    vx, vy, vz = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-9:
        return None
    return nx / ln, ny / ln, nz / ln


def main() -> int:
    if len(sys.argv) < 3:
        print("用法: r567_visual_probe.py <map.vmf> <out.json>")
        return 2
    vmf_path, out_path = sys.argv[1], sys.argv[2]
    text = Path(vmf_path).read_text(encoding="utf-8", errors="ignore")

    used = collections.Counter()          # 非 TOOLS 材质 → 面数
    roof_faces = []                       # (材质, 方位角°, 坡度°)
    for block in iter_side_blocks(text):
        mm = MAT_RX.search(block)
        if not mm:
            continue
        m = mm.group(1)
        if m.lower().startswith("tools/"):
            continue
        used[m] += 1
        if ROOF_RX.search(m.lower()):
            pm = PLANE_RX.search(block)
            n = side_normal(pm.group(1)) if pm else None
            if n is None:
                continue
            nz = n[2]
            if 0.02 < abs(nz) < 0.985:    # 只统计斜坡面（平屋面/竖直面不算形态）
                az = math.degrees(math.atan2(n[1], n[0]))
                pitch = math.degrees(math.asin(abs(nz)))
                roof_faces.append((m, az, pitch))

    # ---- B① 家族覆盖 ----
    fam_detail = {}
    fam_ok = []
    for fam, rx in FAMILY_RULES.items():
        mats = sorted(m for m in used if rx.search(m.lower()))
        fam_detail[fam] = mats
        if len(mats) >= 2:
            fam_ok.append(fam)

    # ---- B② 屋顶形态 ----
    axes = set()
    pitch_bins = set()
    roof_mats = set()
    for m, az, pitch in roof_faces:
        a = az % 180.0
        axes.add("x" if (a < 45.0 or a >= 135.0) else "y")
        pitch_bins.add(int(round(pitch / 5.0) * 5))
        roof_mats.add(m)

    out = {
        "vmf": str(vmf_path),
        "materials_used": len(used),
        "family": {"ok": fam_ok, "ok_count": len(fam_ok), "detail": fam_detail},
        "roof": {
            "ridge_dirs": len(axes),
            "slope_bands": len(pitch_bins),
            "roof_materials": len(roof_mats),
            "axes": sorted(axes),
            "pitch_bins_deg": sorted(pitch_bins),
            "roof_mats": sorted(roof_mats),
            "sloped_faces": len(roof_faces),
        },
    }
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"VISUAL_PROBE_OK family={len(fam_ok)} ({'/'.join(fam_ok)}) roof: ridge={len(axes)} slope={len(pitch_bins)} mat={len(roof_mats)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())