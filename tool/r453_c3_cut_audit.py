# -*- coding: utf-8 -*-
"""r453_c3_cut_audit.py —— 只读审计：电梯竖井切洞在 c3 上到底切了什么。

背景：
    R451 的 r451_cut_holes.py 在 wheat c3 上切了 96 个刷体（c2 只有 18 个），
    且 c3 的 top=1038 在 R448 已被证明是虚构标高（附近 400u 内无 nav）。
    本脚本不改任何文件，只把「与竖井柱相交的世界刷体」逐块量出来：
    位置、厚度、2D 尺寸、是否整块落在洞口内、材质、以及按尺寸做的初判
    （楼板 / 踏步 / 其他），供决定切洞过滤规则。

用法：
    python tool/r453_c3_cut_audit.py --vmf <c3.vmf> --out reports/r453_c3_cut_audit.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r451_cut_holes as cut  # noqa: E402  复用解析/重建逻辑，保证与切洞口径一致


def classify(bb, hole_half: float, thick: float) -> str:
    """按尺寸初判刷体类型（仅供人工复核，不是最终规则）。

    楼板：厚度薄（<=32）且 2D 覆盖大（任一边 > 200）
    踏步：厚度 <= 48 且 2D 面积小（两边都 <= 96）——楼梯级典型 16 深 × 128 宽以内
    其他：其余（井壁、柱、大体积结构）
    """
    w = bb[1] - bb[0]
    d = bb[3] - bb[2]
    if thick <= 32 and max(w, d) > 200:
        return "楼板候选"
    if thick <= 48 and max(w, d) <= 96 and min(w, d) >= 8:
        return "踏步候选"
    return "其他"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vmf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--half", type=float, default=80.0)
    # R453：metro c2 的现役 VMF 是 R426 代次，func_elevator 还没有 origin 键；
    # 允许命令行显式给井位与顶层，口径与实体键一致，便于对老图做同样的只读审计。
    ap.add_argument("--origin", help="覆盖井位：'x y z'")
    ap.add_argument("--top", type=float, help="覆盖顶层 z")
    args = ap.parse_args()

    src = Path(args.vmf)
    text = src.read_bytes().decode("utf-8")
    if args.origin:
        cx, cy, cz = (float(v) for v in args.origin.split())
    else:
        cx, cy, cz = cut.elevator_origin(text)
    if args.top is not None:
        top_z = args.top
    else:
        seg = text[text.index('"classname" "func_elevator"'):][:600]
        m = re.search(r'"top" "[-\d.]+ [-\d.]+ ([-\d.]+)"', seg)
        top_z = float(m.group(1)) if m else cz
    half = args.half
    hx0, hx1, hy0, hy1 = cx - half, cx + half, cy - half, cy + half
    zcut0, zcut1 = cz + 1.0, top_z - 1.0

    lines = text.split("\n")
    world_start = next(i for i, ln in enumerate(lines) if ln.strip() == "world")
    w_end = cut.brace_end(lines, world_start)
    solids = []
    i = world_start
    while i < w_end:
        if lines[i].strip() == "solid":
            e = cut.brace_end(lines, i)
            solids.append((i, e))
            i = e + 1
        else:
            i += 1

    hit = []
    for a, b in solids:
        planes, bb = cut.parse_solid(lines, a, b)
        if not planes:
            continue
        if bb[5] <= zcut0 or bb[4] >= zcut1:
            continue
        if bb[1] < hx0 or bb[0] > hx1 or bb[3] < hy0 or bb[2] > hy1:
            continue
        thick = bb[5] - bb[4]
        poly = cut.poly_from_prism(planes)
        fully = bb[0] >= hx0 and bb[1] <= hx1 and bb[2] >= hy0 and bb[3] <= hy1
        mat_m = re.search(r'"material" "([^"]+)"', "\n".join(lines[a:b + 1]))
        hit.append({
            "line": a + 1, "z": [round(bb[4], 2), round(bb[5], 2)], "thick": round(thick, 2),
            "x": [round(bb[0], 2), round(bb[1], 2)], "y": [round(bb[2], 3), round(bb[3], 2)],
            "w": round(bb[1] - bb[0], 2), "d": round(bb[3] - bb[2], 2),
            "poly_ok": poly is not None, "fully_inside": fully,
            "material": mat_m.group(1) if mat_m else "",
            "guess": classify(bb, half, thick),
        })

    # 按 z 底板分组，看看竖井穿过多少层结构
    bands = {}
    for h in hit:
        key = f"{h['z'][0]:.0f}"
        bands.setdefault(key, []).append(h)

    summary = {
        "vmf": str(src), "size": src.stat().st_size,
        "elevator_origin": [cx, cy, cz], "top": top_z, "hole_half": half,
        "z_window": [zcut0, zcut1],
        "world_solids": len(solids),
        "hit_count": len(hit),
        "fully_inside": sum(1 for h in hit if h["fully_inside"]),
        "poly_fail": sum(1 for h in hit if not h["poly_ok"]),
        "by_guess": {},
        "by_band": {k: len(v) for k, v in sorted(bands.items(), key=lambda t: float(t[0]))},
        "items": hit,
    }
    for h in hit:
        summary["by_guess"][h["guess"]] = summary["by_guess"].get(h["guess"], 0) + 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"origin=({cx},{cy},{cz}) top={top_z} 窗口 z={zcut0}..{zcut1}")
    print(f"世界刷体={len(solids)} 命中={len(hit)} 整块删除={summary['fully_inside']} 重建失败={summary['poly_fail']}")
    print(f"初判={summary['by_guess']}")
    print(f"按 z 底板分组={summary['by_band']}")
    print(f"写盘 {out} {out.stat().st_size} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
