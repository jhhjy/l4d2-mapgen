# -*- coding: utf-8 -*-
"""R552-3 v2 · D2_08 / D3_05 两面：玻璃幕墙 → 有窗立面（整皮替换）

## 为什么不是"在墙上开洞"那么简单（射线实测）
这两个"楼"是**薄壳**：院内四壁就是外墙本身，墙厚 16–24u，肉眼看到的 `coord2map/window_glass`
只是最内一层；外面还有两层皮：
  · `glass/urban_glass_03` 二次玻璃片（4u 厚，挂在外侧 3u 处，只覆盖窗带中段）
  · `coord2map/facade_concrete` 小混凝土牌（110×63u）与 `coord2map/shopfront` 楣带
而且**玻璃后面没有室内空腔**（主代理原设想的"假室内放灯"在这两栋不成立）：
面板背面之后就是户外/对面的墙。所以：

  · 只在 window_glass 面板上开洞 → 洞被外层二次玻璃挡住 → 看不见、也不透光（白做）
  · 深 40u 洞 → 面板只有 16–24u，会外凸 16u 到街上（不可接受）

## 因此本版做法：整皮替换
对每面：把该面的**全部皮**（window_glass 面板 + 同一 a/z 范围内的二次玻璃片 + 混凝土牌 + 楣带）
一并删除，在该面最外层的平面上重建一层「墩子 + 真洞口 + 玻璃 + 窗框 + 窗内灯」。
洞深 = 从最外层皮到面板背面（实测 27u 一类），不外凸；玻璃 4u 厚贴洞底前 4u；灯仍在洞内 8u。

## 参数（对定稿 40/36/8 的偏离，逐面数据见 stats.faces）
- 洞深 R = 该面皮的总厚（最外层到面板背面），上限 40
- 玻璃前表面 = R − 4；窗框 8u 占 0..R−4
- 窗内光灯：`_light 255 230 200 40` / `_distance 120`，洞内 8u（灯→玻璃 = R−12）
- 门/卷帘只落地面层；本批 20 面窗带底 420/438 全架空 → 抽到门/卷帘按窗处理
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
                              MAT_GLASS, MAT_FRAME, MAT_PIPE, MAT_SIGN, MAT_GRIME)

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin13\golden_medium_wall_pin13.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_d2d3"
SEED = 20261215
BAY = 500.0
P_DOOR, P_SHUTTER, P_WINDOW = 0.08, 0.12, 0.55
WIN_W, WIN_H = 96.0, 128.0
GLASS_T, FRAME_W = 4.0, 8.0
LIGHT_D = 8.0
LIGHT_RGB, LIGHT_B, LIGHT_DIST = (255, 230, 200), 40, 120
GROUND_TOL = 300.0
SKIN_PAD = 12.0     # 判定"属于这面皮"的法线向容差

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


def main():
    buf = open(BASE, "rb").read()
    txt = buf.decode("utf-8", "replace")
    spans = solid_spans(txt)

    # 先解析全部 solid 的 bbox，便于"整皮"归集
    allb = []
    for si, (s, e) in enumerate(spans):
        sides = parse_sides(txt[s:e])
        if len(sides) < 4:
            allb.append(None)
            continue
        allb.append({"span": (s, e), "sides": sides, "bbox": bbox_of_sides(sides)})

    picked = []
    used = set()
    for (sid, nax, coord, sgn, ar, zr, name) in FACES:
        hit = None
        for si, b in enumerate(allb):
            if b is None or si in used or len(b["sides"]) != 6:
                continue
            bb = b["bbox"]
            bb_ar = (bb[0], bb[1]) if nax == "y" else (bb[2], bb[3])
            bb_zr = (bb[4], bb[5])
            # 法线轴上的两个面，必须有一个落在 coord 上（±1u）——上一版漏了这条，导致同一面被匹配两次
            lo, hi = (bb[2], bb[3]) if nax == "y" else (bb[0], bb[1])
            if (abs(bb_ar[0] - ar[0]) < 1.0 and abs(bb_ar[1] - ar[1]) < 1.0
                    and abs(bb_zr[0] - zr[0]) < 1.0 and abs(bb_zr[1] - zr[1]) < 1.0
                    and (abs(lo - coord) < 1.0 or abs(hi - coord) < 1.0)):
                hit = si
                break
        if hit is None:
            raise RuntimeError("面 %s(#%d) 定位失败" % (name, sid))
        used.add(hit)
        picked.append({"si": hit, **allb[hit], "sid": sid, "nax": nax, "coord": coord,
                       "sgn": sgn, "ar": ar, "zr": zr, "name": name})
    print("面板定位 %d/%d（无重复）" % (len(picked), len(FACES)))

    rng = random.Random(SEED)
    maxid = max(int(x) for x in re.findall(r'"id"\s+"(\d+)"', txt))
    next_id = [maxid + 10]
    next_side = [7_000_000]
    stats = {"base": os.path.basename(BASE), "seed": SEED, "bays": [], "openings": {}, "accessories": {},
             "win_lights": 0, "faces": [], "skin_removed": 0, "forced": []}

    # --- 强制删皮：由 _r552_sweep.py 的遮挡闭环清扫产出（force_cut.json） ---
    # 匹配式归集偶尔漏掉"跨面边界/贴得稍远"的二次玻璃片，清扫用射线实测谁真挡在前面，
    # 把该 solid 的 bbox 写进 force_cut.json，这里按 bbox 精确认领（±0.05u）并归给重叠最大的面。
    FORCE = os.path.join(OUT_DIR, "force_cut.json")
    forced_by_face = {i: [] for i in range(len(picked))}
    if os.path.exists(FORCE):
        for fb in json.load(open(FORCE, encoding="utf-8"))["bboxes"]:
            for si, b in enumerate(allb):
                if b is None or si in used:
                    continue
                bbx = b["bbox"]
                if max(abs(bbx[k] - fb[k]) for k in range(6)) > 0.05:
                    continue
                best, bestov = None, -1e18
                for q, p in enumerate(picked):
                    nq = p["nax"]
                    ar2 = (bbx[0], bbx[1]) if nq == "y" else (bbx[2], bbx[3])
                    ov = min(ar2[1], p["ar"][1]) - max(ar2[0], p["ar"][0])
                    ovz = min(bbx[5], p["zr"][1]) - max(bbx[4], p["zr"][0])
                    score = min(ov, ovz)
                    if score > bestov:
                        bestov, best = score, q
                if best is not None:
                    forced_by_face[best].append((si, b))
                    used.add(si)
                    stats["forced"].append({"face": picked[best]["name"], "brush": si,
                                            "bbox": [round(v, 2) for v in bbx]})
                break
    if stats["forced"]:
        print("强制删皮 %d 块：%s" % (len(stats["forced"]),
              [(x["face"], x["brush"]) for x in stats["forced"]]))

    repl, lights = {}, []

    for pi, p in enumerate(picked):
        nax, coord, sgn, (a0, a1), (z0, z1) = p["nax"], p["coord"], p["sgn"], p["ar"], p["zr"]
        bb = p["bbox"]
        panel_front = coord
        panel_back = bb[3] if (nax == "y" and sgn < 0) else \
                     (bb[2] if nax == "y" else (bb[1] if sgn < 0 else bb[0]))

        # --- 归集这一面的所有皮 ---
        skin = [(pi, p)] + forced_by_face.get(pi, [])
        for si, b in enumerate(allb):
            if b is None or si == p["si"] or si in used:
                continue
            bb2 = b["bbox"]
            ar2 = (bb2[0], bb2[1]) if nax == "y" else (bb2[2], bb2[3])
            zr2 = (bb2[4], bb2[5])
            lo2, hi2 = (bb2[2], bb2[3]) if nax == "y" else (bb2[0], bb2[1])
            inside_a = (min(ar2[1], a1) - max(ar2[0], a0)) >= 0.70 * max(1e-6, ar2[1] - ar2[0])
            inside_z = (min(zr2[1], z1) - max(zr2[0], z0)) >= 0.70 * max(1e-6, zr2[1] - zr2[0])
            near = (min(abs(lo2 - panel_front), abs(hi2 - panel_front)) <= SKIN_PAD
                    or min(abs(lo2 - panel_back), abs(hi2 - panel_back)) <= SKIN_PAD)
            if inside_a and inside_z and near:
                skin.append((si, b))
                used.add(si)
                stats.setdefault("skin_extra", []).append(
                    {"face": p["name"], "brush": si,
                     "bbox": [round(v, 2) for v in bb2], "mat": b["sides"][0].get("mat", "?")})
        # 皮的总厚：最外层到面板背面
        coords = []
        for si, b in skin:
            lo2, hi2 = (b["bbox"][2], b["bbox"][3]) if nax == "y" else (b["bbox"][0], b["bbox"][1])
            coords += [lo2, hi2]
        outer = max(coords) if sgn > 0 else min(coords)
        R = min(40.0, abs(outer - panel_back))
        R = max(12.0, R)
        glass_front = R - GLASS_T
        stats["faces"].append({"name": p["name"], "sid": p["sid"], "skin_brushes": len(skin),
                              "outer": round(outer, 2), "panel_back": round(panel_back, 2),
                              "reveal": round(R, 1), "glass_front": round(glass_front, 1),
                              "lamp_to_glass": round(glass_front - LIGHT_D, 1)})
        stats["skin_removed"] += len(skin)

        length = a1 - a0
        n_bays = max(1, int(round(length / BAY)))
        edges = [a0 + length * k / n_bays for k in range(n_bays + 1)]
        pieces = []
        # 新皮从 outer 平面往 panel_back 方向长
        def c_of(d):
            """d=0 在最外层平面，向墙里量"""
            return outer - sgn * d

        def add(ax0, ax1, az0, az1, d0, d1, mat):
            if ax1 - ax0 < 0.6 or az1 - az0 < 0.6 or d1 - d0 < 0.6:
                return
            c0, c1 = c_of(d0), c_of(d1)
            if nax == "y":
                nb = [ax0, ax1, min(c0, c1), max(c0, c1), az0, az1]
            else:
                nb = [min(c0, c1), max(c0, c1), ax0, ax1, az0, az1]
            pieces.append(solid_text(next_id[0], p["sides"], p["bbox"], nb, all_same(mat), next_side))
            next_id[0] += 1

        def outside(ax0, ax1, az0, az1, off, depth, mat):
            if nax == "y":
                c0, c1 = outer + sgn * (off + depth), outer + sgn * off
                nb = [ax0, ax1, min(c0, c1), max(c0, c1), az0, az1]
            else:
                c0, c1 = outer + sgn * (off + depth), outer + sgn * off
                nb = [min(c0, c1), max(c0, c1), ax0, ax1, az0, az1]
            pieces.append(solid_text(next_id[0], p["sides"], p["bbox"], nb, all_same(mat), next_side))
            next_id[0] += 1

        for bi in range(n_bays):
            bx0, bx1 = edges[bi], edges[bi + 1]
            bw = bx1 - bx0
            r = rng.random()
            kind = ("door" if r < P_DOOR else
                    "shutter" if r < P_DOOR + P_SHUTTER else
                    "window" if r < P_DOOR + P_SHUTTER + P_WINDOW else "plain")
            if kind in ("door", "shutter") and z0 > GROUND_TOL:
                kind = "window"
            stats["bays"].append({"face": p["name"], "bay": bi, "a0": round(bx0, 2),
                                  "a1": round(bx1, 2), "kind": kind, "roll": round(r, 4)})
            if kind == "plain":
                add(bx0, bx1, z0, min(z0 + 60.0, z1), 0.0, R, MAT_GRIME)
                add(bx0, bx1, min(z0 + 60.0, z1), z1, 0.0, R, MAT_WALL)
                continue

            ow = min(WIN_W, max(48.0, bw - 40.0))
            oh = min(WIN_H, max(64.0, (z1 - z0) - 80.0))
            oc = (bx0 + bx1) / 2
            ox0, ox1 = oc - ow / 2, oc + ow / 2
            oz0 = z0 + (z1 - z0 - oh) / 2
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
                lights.append((cx, outer - sgn * LIGHT_D, cz))
            else:
                lights.append((outer - sgn * LIGHT_D, cx, cz))
            stats["win_lights"] += 1
            stats["openings"][kind] = stats["openings"].get(kind, 0) + 1

        for bi in range(0, n_bays, 2):
            px = edges[bi] + 24.0
            outside(px, px + 16.0, z0 - 4.0, z1, 0.0, 8.0, MAT_PIPE)
            stats["accessories"]["pipe"] = stats["accessories"].get("pipe", 0) + 1
        # 招牌：每 3 开间一块，但**必须避让窗洞**（否则自家招牌糊在窗上，射线上第一个面变成 shopfront）
        for bi in range(0, n_bays, 3):
            bay = [b for b in stats["bays"] if b["face"] == p["name"] and b["bay"] == bi][0]
            sx0 = edges[bi] + 40.0
            sx1 = min(edges[bi] + 240.0, edges[bi + 1] - 40.0)
            if sx1 - sx0 <= 60.0:
                continue
            if bay["kind"] == "window":
                # 窗洞上沿之上 8u 起，最高到 z1-4
                oh = min(WIN_H, max(64.0, (z1 - z0) - 80.0))
                oz1 = z0 + (z1 - z0 - oh) / 2 + oh
                sz0 = oz1 + 8.0
                sz1 = min(sz0 + 64.0, z1 - 4.0)
                if sz1 - sz0 < 40.0:      # 头顶空间不够就干脆不挂
                    continue
                outside(sx0, sx1, sz0, sz1, 0.0, 10.0, MAT_SIGN)
            else:
                outside(sx0, sx1, z1 - 140.0, z1 - 76.0, 0.0, 10.0, MAT_SIGN)
            stats["accessories"]["sign"] = stats["accessories"].get("sign", 0) + 1

        repl[pi] = ("".join(pieces), [b["span"] for si, b in skin])

    # --- 文本重建：先删所有旧皮，再在第一个被删位插入新皮 ---
    dels = []
    for pi, (newpfx, skinspans) in repl.items():
        for sp in skinspans:
            dels.append(sp)
    dels.sort()
    # 用替换法：按 span 从后向前，第一个（最靠前）写入新皮
    out = txt
    anchor_done = {}
    # 建立 span -> 新皮 的映射（每个面只在它最靠前的那块皮肤处写一次）
    span2new = {}
    for pi, (newpfx, skinspans) in repl.items():
        s0 = min(skinspans)
        span2new[s0] = newpfx
    for (s, e) in sorted(dels, reverse=True):
        newp = span2new.get((s, e), "")
        out = out[:s] + (newp.rstrip("\n") if newp else "") + out[e:]

    if lights:
        blocks = [light_entity(x, y, z, next_id[0] + 10 * (i + 1))
                  for i, (x, y, z) in enumerate(lights)]
        out = W.append_top_level(out, blocks)

    stats["openings_total"] = sum(stats["openings"].values())
    stats["brush_delta"] = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', out)) - len(spans)
    stats["side_delta"] = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out)) - \
        len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt))

    base_ents = len(re.findall(r'(?m)^entity[ \t]*$', txt))
    base_light = len(re.findall(r'"classname"\s+"light"', txt))
    ents = len(re.findall(r'(?m)^entity[ \t]*$', out))
    lig = len(re.findall(r'"classname"\s+"light"', out))
    chk = [("顶层实体", ents, base_ents + stats["win_lights"]),
           ("light", lig, base_light + stats["win_lights"]),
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
    print("\n开间 %d；开口 %s 合计 %d；窗内灯 %d" %
          (len(stats["bays"]), stats["openings"], stats["openings_total"], stats["win_lights"]))
    print("删旧皮 %d 块；brush Δ%+d  side Δ%+d" % (stats["skin_removed"], stats["brush_delta"], stats["side_delta"]))
    print("附件 %s" % stats["accessories"])
    print("已写 %s (%d B)" % (p_out, stats["size"]))
    for f in stats["faces"]:
        print("  %-12s 皮%2d块 外皮%.2f 背面%.2f 洞深%5.1f 玻璃前%5.1f 灯→玻璃%5.1f"
              % (f["name"], f["skin_brushes"], f["outer"], f["panel_back"], f["reveal"],
                 f["glass_front"], f["lamp_to_glass"]))


if __name__ == "__main__":
    main()