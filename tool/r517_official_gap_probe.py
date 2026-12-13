# -*- coding: utf-8 -*-
# R517 腿I：官方 BSP 安全室门周边刷子 dump（只读），供人工核对洞口净宽/净高
import json
from pathlib import Path

from srctools.bsp import BSP

TARGETS = {
    "c1m1_hotel_checkpoint_entrance": (
        r"D:\L4D2_Work\loose_archive\20261210-2214\c1m1_hotel.bsp",
        (1832.0, 4618.0, 1236.37),
    ),
    "c1m2_streets_checkpoint_entrance": (
        r"D:\L4D2_Work\loose_archive\20261210-2214\c1m2_streets.bsp",
        (-7504.0, -4584.0, 438.0),
    ),
    "c1m2_streets_checkpoint_exit": (
        r"D:\L4D2_Work\loose_archive\20261210-2214\c1m2_streets.bsp",
        (2294.0, 4942.0, 500.367),
    ),
}

out = {}
for label, (path, origin) in TARGETS.items():
    bsp = BSP(path)
    ox, oy, oz = origin
    near = []
    # bsp.brushes 世界刷子；sides 取顶点求 bbox
    for bi, br in enumerate(bsp.brushes):
        verts = []
        for side in br.sides:
            # side 可能有 .planes / vertices 属性，兜底空跳过
            for attr in ("vertices", "verts"):
                v = getattr(side, attr, None)
                if v:
                    verts.extend(v)
        if not verts:
            continue
        xs = [v[0] for v in verts]; ys = [v[1] for v in verts]; zs = [v[2] for v in verts]
        mn = [min(xs), min(ys), min(zs)]
        mx = [max(xs), max(ys), max(zs)]
        # 与门 origin XY 距离 256u 内
        if abs((mn[0]+mx[0])/2 - ox) < 256 and abs((mn[1]+mx[1])/2 - oy) < 256:
            near.append({"brush": bi, "bbox": [[round(v, 1) for v in mn],
                                                [round(v, 1) for v in mx]]})
    out[label] = {"origin": origin, "near_brush_count": len(near), "near": near[:40]}

P = Path(r"D:\L4D2_Work\_r517\observe\saferoom_door\official_gap_probe.json")
P.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
for label, data in out.items():
    print(f"== {label}: {data['near_brush_count']} brushes near ==")
    for n in data["near"][:12]:
        print("  b%5d  x[%.0f,%.0f] y[%.0f,%.0f] z[%.0f,%.0f]" % (
            n["brush"], n["bbox"][0][0], n["bbox"][1][0],
            n["bbox"][0][1], n["bbox"][1][1],
            n["bbox"][0][2], n["bbox"][1][2]))
