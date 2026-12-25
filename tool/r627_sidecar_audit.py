# -*- coding: utf-8 -*-
"""R627 侧车审计：与 coord2map.mjs auditSolidPlanes 同口径统计 VMF 笔刷平面。

用途：
- 给非 coord2map 生成器（bridge / maze）补 .gen.stats.json 的 brushAudit 字段，
  让门禁 `gen.brush_planes_unique` 从 UNKNOWN 转为可验证真值；
- 同时可按最终 VMF 的真实包围盒（maxCoord）确定雾终/远裁平面，
  避免阈值靠拍脑袋或写死。

口径（对齐 coord2map.mjs）：
- 逐个 solid{} 配对花括号，读取每个 side 的 "plane" 三点；
- 平面法线按三位小数归一化、距离按两位小数，重复的 (nx,ny,nz,d) 计为 dupPlanes；
- faces 为所有 side 平面总数，solids 为 solid 块总数；
- maxCoord 为所有平面点坐标绝对值的最大值，boundsOut 为任一坐标超 ±32768 的平面数。
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

PLANE_RX = re.compile(r'"plane"\s+"\(\s*([-0-9.eE]+)\s+([-0-9.eE]+)\s+([-0-9.eE]+)\s*\)\s*\(\s*([-0-9.eE]+)\s+([-0-9.eE]+)\s+([-0-9.eE]+)\s*\)\s*\(\s*([-0-9.eE]+)\s+([-0-9.eE]+)\s+([-0-9.eE]+)\s*\)"')
SOLID_RX = re.compile(r'(?<![\w])solid\s*\{')


def _solid_blocks(text: str):
    """按花括号配平产出每个 solid 块内部文本（不把嵌套 block 误当结尾）。"""
    for m in SOLID_RX.finditer(text):
        start = m.end() - 1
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


def _plane_key(vals):
    """返回归一化平面键；退化平面返回 None。

    与 coord2map.mjs 完全一致：法线主分量取正、坐标三位小数、d 两位小数，
    重复判定只在单个 solid 内进行（不同 solid 共面不算重复）。
    """
    x1, y1, z1, x2, y2, z2, x3, y3, z3 = vals
    ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
    vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-9:
        return None
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    if abs(nx) > 1e-6:
        f = 0
    elif abs(ny) > 1e-6:
        f = 1
    else:
        f = 2
    if [nx, ny, nz][f] < 0:
        nx, ny, nz = -nx, -ny, -nz
    d = nx * x1 + ny * y1 + nz * z1
    return "%.3f|%.3f|%.3f|%.2f" % (nx, ny, nz, round(d * 100) / 100)


def audit_vmf_text(text: str) -> dict:
    """统计 VMF 文本的笔刷平面健康度（与 coord2map.mjs auditSolidPlanes 同口径）。"""
    faces = 0
    solids = 0
    dup = 0
    bounds_out = 0
    max_coord = 0.0
    bad_ids = []
    for block in _solid_blocks(text):
        solids += 1
        keys = {}
        solid_faces = 0
        solid_dup = 0
        idm = re.search(r'"id"\s+"(\d+)"', block)
        sid = idm.group(1) if idm else "?"
        for m in PLANE_RX.finditer(block):
            solid_faces += 1
            faces += 1
            vals = [float(v) for v in m.groups()]
            pts = [(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])]
            for p in pts:
                mx = max(abs(p[0]), abs(p[1]), abs(p[2]))
                if mx > max_coord:
                    max_coord = mx
                if mx > 32768.0:
                    bounds_out += 1
            key = _plane_key(vals)
            if key is None:
                continue
            if key in keys:
                solid_dup += 1
            keys[key] = 1
        if solid_dup > 0:
            dup += solid_dup
            bad_ids.append({"id": sid, "dup": solid_dup, "faces": solid_faces})
    return {
        "solids": solids,
        "faces": faces,
        "dupPlanes": dup,
        "boundsOut": bounds_out,
        "maxCoord": int(max_coord),
        "badIds": bad_ids,
    }


def audit_vmf_file(path) -> dict:
    return audit_vmf_text(Path(path).read_text(encoding="utf-8", errors="ignore"))


def fog_floor(max_coord: int, ratio: float = 0.56, farz_ratio: float = 0.94, start_ratio: float = 0.32, max_density: float = 0.85) -> dict:
    """按最终包围盒给雾实体生成合规参数。

    门禁口径：fogend >= 0.55*(2*maxCoord)，fogend <= 0.95*farz，fogmaxdensity <= 0.85。
    这里取 ratio=0.56（留 1% 余量）、farz_ratio=0.94（留 1% 余量）、max_density=0.85。
    """
    short_side = 2 * int(max_coord)
    fog_end = int(math.ceil(short_side * ratio))
    farz = int(math.ceil(fog_end / farz_ratio))
    return {
        "shortSide": short_side,
        "fogFloor": int(math.ceil(short_side * 0.55)),
        "fogStart": int(round(fog_end * start_ratio)),
        "fogEnd": fog_end,
        "farz": farz,
        "fogMaxDensity": max_density,
        "fogEndRatio": round(fog_end / short_side, 4),
        "fogEndOverFarz": round(fog_end / farz, 4),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("vmf")
    ap.add_argument("--out")
    ap.add_argument("--fog", action="store_true", help="同时打印按 maxCoord 计算的雾合规参数")
    args = ap.parse_args()
    res = audit_vmf_file(args.vmf)
    if args.fog:
        res["fogFloor"] = fog_floor(res["maxCoord"])
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())