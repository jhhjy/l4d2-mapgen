# -*- coding: utf-8 -*-
"""R552-3 · D2_08 / D3_05 两面开口（玻璃幕墙 → 有窗立面）

主代理指派的第 1 优先项：这两栋是 7 张"玻璃黑帧"的直接源头。

## 探到的真实构造（射线逐层，报告见 reports/r552_D208_D305_targets.md 续篇）
每面都是**玻璃三明治**：`coord2map/window_glass`(24u 主层) + `coord2map/facade_concrete`(3u)
+ `glass/urban_glass_03`(5u)。从院内看：玻璃面 0u → 混凝土 22u → 第二层玻璃 27u。
即：**玻璃后面不是室内空腔，是夹心实层**（主代理原先假设的"假室内放灯"在这两栋不成立）。

## 因此本批参数（与样本楼 40/36/8 的差异，理由写在报告里）
- 洞深 R = min(40, 背后夹层净距 − 4)；没有夹心背层的面 R = 面板厚度（**一律不外凸**）
- 玻璃 4u 厚，前表面在 R−4
- 窗框 8u，占 0..R−4
- 窗内光灯仍按定稿：`_light 255 230 200 40` / `_distance 120`，放在**洞口内 8u**
  → 灯到玻璃前表面距离 = (R−4) − 8，D2_08 系 ≈ 6u、无夹心面 ≈ 12u，都远小于 120

## 规则
- 500u 一个开间；概率 门 8% / 卷帘 12% / 窗 55% / 纯墙 25%
- **门/卷帘只落地面层**：本批 20 面窗带底 z ∈ {438, 420}，全部架空，抽到门/卷帘按窗处理
- 附件独立：落水管每 2 开间、招牌每 3 开间、空调窗下 25%、底部 60u 污渍带（拆 brush，不贴面片）
- 输出走 vmf_write.append_top_level + 出口硬断言（实体/light/solid/side/花括号/尾部）
"""
import json
import os
import random
import re
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W
import raycast_fast as RF
from make_r552_sample import (solid_spans, parse_sides, bbox_of_sides,
                              solid_text, all_same, light_entity, MAT_WALL,
                              MAT_GLASS, MAT_FRAME, MAT_DOOR, MAT_SHUTTER,
                              MAT_PIPE, MAT_SIGN, MAT_AC, MAT_GRIME)

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_d2d3"
SEED = 20261215
BAY = 500.0
P_DOOR, P_SHUTTER, P_WINDOW = 0.08, 0.12, 0.55
WIN_W, WIN_H = 96.0, 128.0
GLASS_T = 4.0
FRAME_W = 8.0
LIGHT_D = 8.0
LIGHT_RGB, LIGHT_B, LIGHT_DIST = (255, 230, 200), 40, 120
GROUND_TOL = 300.0        # 窗带底低于此值才允许门/卷帘

# sid, 法线轴, 玻璃面坐标, 法线方向, a 轴范围, z 范围, 名字
FACES = [
    (1286, "y", 694.35, -1, (1013.36, 1411.59), (438, 816), "D2_08北内"),
    (1287, "y", 694.35, -1, (1539.59, 1937.82), (438, 816), "D2_08北内东"),
    (1289, "y", -47.17, -1, (1013.36, 1411.59), (438, 816), "D2_08南外"),
    (1290, "y", -47.17, -1, (1539.59, 1937.82), (438, 816), "D2_08南外东"),
    (1292, "x", 1013.36, -1, (-47.17, 271.59), (438, 816), "D2_08西外"),
    (1293, "x", 1013.36, -1, (399.59, 718.35), (438, 816), "D2_08西外北"),
    (1295, "x", 1937.82, +1, (-47.17, 271.59), (438, 816), "D2_08东外"),
    (1296, "x", 1937.82, +1, (399.59, 718.35), (438, 816), "D2_08东外北"),
    (1300, "x", 1467.59, -1, (-23.17, 271.59), (438, 804), "D2_08内院西"),
    (1301, "x", 1467.59, +1, (399.59, 694.35), (438, 804), "D2_08内院东"),
    (1480, "x", 3367.59, -1, (970.18, 1411.59), (420, 660), "D3_05内院西"),
    (1481, "x", 3383.59, +1, (1539.59, 1981.00), (420, 660), "D3_05内院东"),
    (1466, "y", 1981.00, +1, (2832.50, 3311.59), (420, 672), "D3_05北内"),
    (1467, "y", 1981.00, +1, (3439.59, 3918.68), (420, 672), "D3_05北内东"),
    (1469, "y", 946.18, -1, (2832.50, 3311.59), (420, 672), "D3_05南外"),
    (1470, "y", 946.18, -1, (3439.59, 3918.68), (420, 672), "D3_05南外东"),
    (1472, "x", 2832.50, -1, (946.18, 1411.59), (420, 672), "D3_05西外"),
    (1473, "x", 2832.50, -1, (1539.59, 2005.00), (420, 672), "D3_05西外北"),
    (1475, "x", 3918.68, +1, (946.18, 1411.59), (420, 672), "D3_05东外"),
    (1476, "x", 3918.68, +1, (1539.59, 2005.00), (420, 672), "D3_05东外北"),
]


def measure(vmf_txt, brushes, BR, cells, cell, nax, coord, sgn, ar, zr):
    """返回 (wall_th, clear)：面板厚度、玻璃面到背后第一个夹心面的净距（无则 None）"""
    c = (ar[0] + ar[1]) / 2
    z = (zr[0] + zr[1]) / 2
    base = np.array([c, coord, z]) if nax == "y" else np.array([coord, c, z])
    n_out = np.array([0.0, sgn, 0.0]) if nax == "y" else np.array([sgn, 0.0, 0.0])
    # 从玻璃面往里 5u 起，找第一个"非本面板"的面
    o = base - n_out * 5.0
    r = RF.cast(BR, cells, cell, o, -n_out, 600.0)
    clear = None
    if r is not None:
        t, bid, fidx = r
        # 排除落在这块面板自身厚度内的自面（面板厚度未知，先按 5+t 记，后面与 wall_th 比）
        clear = 5.0 + t
    return clear


def main():
    buf = open(BASE, "rb").read()
    txt = buf.decode("utf-8", "replace")
    spans = solid_spans(txt)

    # 定位 20 块面板（bbox 签名匹配：a 轴范围 + z 范围 + 法线坐标）
    picked = []
    for si, (s, e) in enumerate(spans):
        blk = txt[s:e]
        sides = parse_sides(blk)
        if len(sides) != 6:
            continue
        bb = bbox_of_sides(sides)
        for (sid, nax, coord, sgn, ar, zr, name) in FACES:
            bb_ar = (bb[0], bb[1]) if nax == "y" else (bb[2], bb[3])
            bb_zr = (bb[4], bb[5])
            if (abs(bb_ar[0] - ar[0]) < 1.0 and abs(bb_ar[1] - ar[1]) < 1.0
                    and abs(bb_zr[0] - zr[0]) < 1.0 and abs(bb_zr[1] - zr[1]) < 1.0):
                picked.append({"span": (s, e), "sides": sides, "bbox": bb, "sid": sid,
                               "nax": nax, "coord": coord, "sgn": sgn, "ar": ar, "zr": zr,
                               "name": name})
                break
    print("面板定位 %d/%d" % (len(picked), len(FACES)))
    if len(picked) != len(FACES):
        raise RuntimeError("面板定位不全：%d" % len(picked))

    BR, cells, cell, wbbox, brushes = RF.load(BASE)

    maxid = max(int(x) for x in re.findall(r'"id"\s+"(\d+)"', txt))
    next_id = [maxid + 10]
    next_side = [7_000_000]
    rng = random.Random(SEED)
    stats = {"seed": SEED, "bays": [], "openings": {}, "accessories": {},
             "win_lights": 0, "faces": [], "brushes_removed": 0, "brushes_added": 0}
    repl = {}
    lights = []

    for pi, p in enumerate(picked):
        bb = p["bbox"]
        nax, coord, sgn, (a0, a1), (z0, z1) = p["nax"], p["coord"], p["sgn"], p["ar"], p["zr"]
        # 面板厚度：bbox 在法线轴上的跨度
        wall_th = (bb[3] - bb[2]) if nax == "y" else (bb[1] - bb[0])
        clear = measure(txt, brushes, BR, cells, cell, nax, coord, sgn, p["ar"], p["zr"])
        # 夹心净距：只认"比面板厚度更远"的命中（否则是自身内面）
        D = clear if (clear is not None and clear > wall_th + 1.0) else None
        if D is not None:
            R = min(40.0, D - 4.0)
        else:
            R = min(40.0, wall_th)
        R = max(12.0, R)
        glass_front = R - GLASS_T
        stats["faces"].append({"name": p["name"], "sid": p["sid"], "wall_th": round(wall_th, 1),
                               "clear": None if D is None else round(D, 1),
                               "reveal": round(R, 1), "glass_front": round(glass_front, 1),
                               "lamp_to_glass": round(glass_front - LIGHT_D, 1)})

        length = a1 - a0
        n_bays = max(1, int(round(length / BAY)))
        edges = [a0 + length * k / n_bays for k in range(n_bays + 1)]
        pieces = []

        def add(ax0, ax1, az0, az1, d0, d1, mat):
            """d 从玻璃面向墙里量（外凸禁止：d0≥0）"""
            if ax1 - ax0 < 0.6 or az1 - az0 < 0.6 or d1 - d0 < 0.6:
                return
            c0 = coord - sgn * d0
            c1 = coord - sgn * d1
            if nax == "y":
                nb = [ax0, ax1, min(c0, c1), max(c0, c1), az0, az1]
            else:
                nb = [min(c0, c1), max(c0, c1), ax0, ax1, az0, az1]
            pieces.append(solid_text(next_id[0], p["sides"], bb, nb, all_same(mat), next_side))
            next_id[0] += 1

        def outside(ax0, ax1, az0, az1, off, depth, mat):
            """外凸薄板（落水管/招牌/空调）：从玻璃面向外 off 起"""
            c0 = coord + sgn * (off + depth)
            c1 = coord + sgn * off
            if nax == "y":
                nb = [ax0, ax1, min(c0, c1), max(c0, c1), az0, az1]
            else:
                nb = [min(c0, c1), max(c0, c1), ax0, ax1, az0, az1]
            pieces.append(solid_text(next_id[0], p["sides"], bb, nb, all_same(mat), next_side))
            next_id[0] += 1

        for bi in range(n_bays):
            bx0, bx1 = edges[bi], edges[bi + 1]
            bw = bx1 - bx0
            r = rng.random()
            if r < P_DOOR:
                kind = "door"
            elif r < P_DOOR + P_SHUTTER:
                kind = "shutter"
            elif r < P_DOOR + P_SHUTTER + P_WINDOW:
                kind = "window"
            else:
                kind = "plain"
            # 门/卷帘只落地面层：本批窗带全在 420/438 高度 → 按窗处理
            if kind in ("door", "shutter") and z0 > GROUND_TOL:
                kind = "window"
            stats["bays"].append({"face": p["name"], "bay": bi, "a0": round(bx0, 2),
                                  "a1": round(bx1, 2), "kind": kind, "roll": round(r, 4),
                                  "z0": z0, "z1": z1})

            if kind == "plain":
                add(bx0, bx1, z0, min(z0 + 60.0, z1), 0.0, R, MAT_GRIME)
                add(bx0, bx1, min(z0 + 60.0, z1), z1, 0.0, R, MAT_WALL)
                continue

            ow = min(WIN_W, max(48.0, bw - 40.0))
            oh = min(WIN_H, max(64.0, (z1 - z0) - 80.0))
            oc = (bx0 + bx1) / 2
            ox0, ox1 = oc - ow / 2, oc + ow / 2
            oz0 = z0 + (z1 - z0 - oh) / 2       # 窗带内居中（架空层，没有"离地"概念）
            oz1 = oz0 + oh

            for (ax0, ax1) in ((bx0, ox0), (ox1, bx1)):
                if ax0 >= ax1 - 0.6:
                    continue
                add(ax0, ax1, z0, z0 + 60.0, 0.0, R, MAT_GRIME)
                add(ax0, ax1, z0 + 60.0, z1, 0.0, R, MAT_WALL)
            if oz0 > z0 + 0.6:
                if oz0 > z0 + 60.0:
                    add(ox0, ox1, z0, z0 + 60.0, 0.0, R, MAT_GRIME)
                    add(ox0, ox1, z0 + 60.0, oz0, 0.0, R, MAT_WALL)
                else:
                    add(ox0, ox1, z0, oz0, 0.0, R, MAT_GRIME)
            if oz1 < z1 - 0.6:
                add(ox0, ox1, oz1, z1, 0.0, R, MAT_WALL)

            add(ox0, ox1, oz0, oz1, glass_front, R, MAT_GLASS)
            for (ax0, ax1, az0, az1) in ((ox0, ox0 + FRAME_W, oz0, oz1),
                                         (ox1 - FRAME_W, ox1, oz0, oz1),
                                         (ox0 + FRAME_W, ox1 - FRAME_W, oz0, oz0 + FRAME_W),
                                         (ox0 + FRAME_W, ox1 - FRAME_W, oz1 - FRAME_W, oz1)):
                add(ax0, ax1, az0, az1, 0.0, glass_front, MAT_FRAME)
            cx, cz = oc, (oz0 + oz1) / 2
            if nax == "y":
                lights.append((cx, coord - sgn * LIGHT_D, cz))
            else:
                lights.append((coord - sgn * LIGHT_D, cx, cz))
            stats["win_lights"] += 1
            stats["openings"][kind] = stats["openings"].get(kind, 0) + 1

        # 附件
        for bi in range(0, n_bays, 2):
            px = edges[bi] + 24.0
            outside(px, px + 16.0, z0 - 4.0, z1, 0.0, 8.0, MAT_PIPE)
            stats["accessories"]["pipe"] = stats["accessories"].get("pipe", 0) + 1
        for bi in range(0, n_bays, 3):
            sx0 = edges[bi] + 40.0
            sx1 = min(edges[bi] + 240.0, edges[bi + 1] - 40.0)
            if sx1 - sx0 > 60.0:
                outside(sx0, sx1, z1 - 140.0, z1 - 76.0, 0.0, 10.0, MAT_SIGN)
                stats["accessories"]["sign"] = stats["accessories"].get("sign", 0) + 1

        repl[pi] = "".join(pieces)
        stats["brushes_removed"] += 1
        stats["brushes_added"] += len(pieces)

    out = txt
    for pi in sorted(repl.keys(), reverse=True):
        s, e = picked[pi]["span"]
        out = out[:s] + repl[pi].rstrip("\n") + out[e:]

    if lights:
        blocks = [light_entity(x, y, z, next_id[0] + 10 * (i + 1))
                  for i, (x, y, z) in enumerate(lights)]
        out = W.append_top_level(out, blocks)

    stats["openings_total"] = sum(stats["openings"].values())
    stats["brush_delta"] = stats["brushes_added"] - stats["brushes_removed"]
    stats["side_delta"] = stats["brush_delta"] * 6

    # ---- 出口硬断言 ----
    base_ents = len(re.findall(r'(?m)^entity[ \t]*$', txt))
    base_light = len(re.findall(r'"classname"\s+"light"', txt))
    base_solid = len(spans)
    base_side = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt))
    ents = len(re.findall(r'(?m)^entity[ \t]*$', out))
    lig = len(re.findall(r'"classname"\s+"light"', out))
    sol = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', out))
    sid_n = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out))
    chk = [("顶层实体", ents, base_ents + stats["win_lights"]),
           ("light", lig, base_light + stats["win_lights"]),
           ("solid", sol, base_solid + stats["brush_delta"]),
           ("side", sid_n, base_side + stats["side_delta"]),
           ("花括号", out.count("{") - out.count("}"), 0)]
    print("\n=== 出口断言 ===")
    for c in chk:
        print("  %-8s %-7d 期望 %-7d %s" % (c[0], c[1], c[2], "OK" if c[1] == c[2] else "!!不符"))
    if any(c[1] != c[2] for c in chk) or not out.rstrip().endswith("}"):
        raise RuntimeError("断言未过，拒绝落盘")

    os.makedirs(OUT_DIR, exist_ok=True)
    p_out = os.path.join(OUT_DIR, "r552_d2d3.vmf")
    open(p_out, "w", encoding="utf-8", newline="\n").write(out)
    stats["file"] = os.path.basename(p_out)
    stats["size"] = os.path.getsize(p_out)
    json.dump(stats, open(os.path.join(OUT_DIR, "r552_d2d3_stats.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n开间 %d 个；开口 %s 合计 %d；窗内灯 %d" %
          (len(stats["bays"]), stats["openings"], stats["openings_total"], stats["win_lights"]))
    print("附件 %s" % stats["accessories"])
    print("brush Δ%+d  side Δ%+d" % (stats["brush_delta"], stats["side_delta"]))
    print("已写 %s (%d B)" % (p_out, stats["size"]))
    for f in stats["faces"]:
        print("  %-12s 墙厚%5.1f 夹心净距%6s 洞深%5.1f 玻璃前%5.1f 灯→玻璃%5.1f"
              % (f["name"], f["wall_th"], str(f["clear"]), f["reveal"],
                 f["glass_front"], f["lamp_to_glass"]))


if __name__ == "__main__":
    main()