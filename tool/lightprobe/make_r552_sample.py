# -*- coding: utf-8 -*-
"""R552 立面开口系统 · 样本楼生成器（v3：真开口 + 窗内光灯）

样本：`D3_01前` 那栋楼的三个临街面（`coord2map/brick`，brush#882/#883/#877）
  #882 街面 y=1467.59  法线 -y  范围 x[-4747.18,-4288.41] z[239,605]  长 458.77
  #883 街面 y=1467.59  法线 -y  范围 x[-4160.41,-3701.63] z[239,605]  长 458.78
  #877 街面 x=-3677.63 法线 +x  范围 y[897.10,1411.59]  z[239,617]    长 514.49
  （#877 的 +x 侧街面由贴在外侧的砖饰 brush#3539 证实；对街 #874 在 x=-4747，街宽 1069u）

规则（主代理 R552，不自己另起）：
  1 沿外墙 500u 一个开间（不足 500u 整面算 1 个开间）
  2 概率 门洞 8% / 卷帘门 12% / 窗洞 55% / 纯墙 25%
  3 附件独立：落水管每 2 开间一根、招牌临街面每 3 开间一块、空调外机窗下 25%
  4 窗洞真开口：96x128 洞 + 内缩玻璃 + 洞口一圈窗框 brush
     本图外墙只有 16u 厚，内缩 16u 会与室内墙面共面（z-fighting），故把**窗洞那一段墙**
     加厚到 40u（室内侧多 24u，等于深窗套 embrasure），玻璃放 36..40u
  5 底部 60u 污渍带：不贴面片，把墙 brush 竖向拆成 下60u(污渍材质)+上段(brick)，
     uaxis 是世界坐标，UV 连续不跳
  6 窗内光灯（第 5 项验收）：每扇真窗在洞口内 8u（玻璃前 28u）放一盏
     `_light 255 230 200 40` / `_distance 120`，让 `coord2map/window_glass` 面吃到正面光

两个变体同一次产出：
  prob —— 按概率抽签（真实机制；样本只 3 开间，分布体现不出来）
  demo —— 强制三开间 = 窗洞 / 卷帘门 / 纯墙（机制验证 + 编译 nav 用）
"""
import json
import os
import random
import re
import sys

import numpy as np

sys.path.insert(0, r"D:\L4D2_Work\repo\tool\lightprobe")
import vmf_write as W

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin11fix\golden_medium_wall_pin12.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_r552_sample"
SEED = 20261215
BAY = 500.0
P_DOOR, P_SHUTTER, P_WINDOW = 0.08, 0.12, 0.55

MAT_WALL = "coord2map/brick"
MAT_GLASS = "coord2map/window_glass"
MAT_FRAME = "TOOLS/TOOLSNODRAW"
MAT_DOOR = "metal/metalwall003a"
MAT_SHUTTER = "metal/metal_roof01"
MAT_PIPE = "metal/metalwall003a"
MAT_SIGN = "coord2map/shopfront"
MAT_AC = "metal/metalwall003a"
MAT_GRIME = "concrete/blend_blacktop_02"

WIN_W, WIN_H, WIN_Z0 = 96.0, 128.0, 96.0
DOOR_W, DOOR_H = 96.0, 160.0
WIN_WALL_TH = 40.0
GLASS_D, GLASS_T = 36.0, 4.0
LIGHT_D = 8.0
LIGHT_RGB, LIGHT_B, LIGHT_DIST = (255, 230, 200), 40, 120

# 三个样本面：bbox 签名 + 街面轴向/坐标/入墙方向 + 开间排布轴
TARGETS = [
    dict(bbox=(-4747.18, -4288.41, 1467.59, 1483.59, 239.0, 605.0),
         nax="y", out_v=1467.59, ddir=+1.0, aax="x"),
    dict(bbox=(-4160.41, -3701.63, 1467.59, 1483.59, 239.0, 605.0),
         nax="y", out_v=1467.59, ddir=+1.0, aax="x"),
    dict(bbox=(-3701.63, -3677.63, 897.10, 1411.59, 239.0, 617.0),
         nax="x", out_v=-3677.63, ddir=-1.0, aax="y"),
]


def solid_spans(txt):
    """按括号深度切出所有 solid 文本块 [(start,end)]。

    坑：早先在 bytes 上算 span、拿去做 str 的切片下标 —— 文件里有非 ASCII 字节时
    字节偏移 != 字符偏移，结果插到一半，出现 `\\tsolid\\tsolid` 这种残块
    （本次实测 39 个 brush 只数出 34 个 solid 行，差的 5 个就是被切坏的）。
    统一在 str 上算、在 str 上切。
    """
    out = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*\r?$', txt):
        s = txt.index("{", m.end())
        d, i = 0, s
        while i < len(txt):
            c = txt[i]
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    break
            i += 1
        out.append((m.start(), i + 1))
    return out


def parse_sides(blk):
    sides = []
    for sm in re.finditer(r'side\s*\{(.*?)\n\t\}', blk, re.S):
        sb = sm.group(1)
        pm = re.search(r'"plane"\s+"\s*\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)', sb)
        if not pm:
            continue
        tri = [[float(x) for x in g.split()] for g in pm.groups()]
        mat = re.search(r'"material"\s+"([^"]+)"', sb).group(1)
        ua = re.search(r'"uaxis"\s+"([^"]+)"', sb).group(1)
        va = re.search(r'"vaxis"\s+"([^"]+)"', sb).group(1)
        rot = re.search(r'"rotation"\s+"([^"]*)"', sb)
        lms = re.search(r'"lightmapscale"\s+"([^"]*)"', sb)
        smg = re.search(r'"smoothing_groups"\s+"([^"]*)"', sb)
        n = np.cross(np.array(tri[1]) - np.array(tri[0]), np.array(tri[2]) - np.array(tri[0]))
        n = n / (np.linalg.norm(n) + 1e-12)
        sides.append({"tri": tri, "mat": mat, "uaxis": ua, "vaxis": va,
                      "rot": rot.group(1) if rot else "0",
                      "lms": lms.group(1) if lms else "32",
                      "smg": smg.group(1) if smg else "0", "n": n})
    return sides


def bbox_of_sides(sides):
    P = np.array([p for s in sides for p in s["tri"]])
    return [P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(),
            P[:, 2].min(), P[:, 2].max()]


def remap(tri, ob, nb):
    out = []
    for p in tri:
        q = []
        for k in range(3):
            kmin, kmax = ob[2 * k], ob[2 * k + 1]
            if abs(p[k] - kmin) < 0.05:
                q.append(nb[2 * k])
            elif abs(p[k] - kmax) < 0.05:
                q.append(nb[2 * k + 1])
            else:
                q.append(nb[2 * k] + (p[k] - kmin))
        out.append(q)
    return out


def face_key(n):
    a = int(np.argmax(np.abs(n)))
    return ("+" if n[a] > 0 else "-") + "xyz"[a]


def solid_text(sid, tpl, ob, nb, mat_by_dir, next_side):
    L = ["\tsolid", "\t{", '\t\t"id" "%d"' % sid]
    for s in tpl:
        q = remap(s["tri"], ob, nb)
        mat = mat_by_dir.get(face_key(s["n"]), s["mat"])
        L += ["\tside", "\t{", '\t\t"id" "%d"' % next_side[0],
              '\t\t"plane" "(%g %g %g) (%g %g %g) (%g %g %g)"'
              % (q[0][0], q[0][1], q[0][2], q[1][0], q[1][1], q[1][2], q[2][0], q[2][1], q[2][2]),
              '\t\t"material" "%s"' % mat,
              '\t\t"uaxis" "%s"' % s["uaxis"],
              '\t\t"vaxis" "%s"' % s["vaxis"],
              '\t\t"rotation" "%s"' % s["rot"],
              '\t\t"lightmapscale" "%s"' % s["lms"],
              '\t\t"smoothing_groups" "%s"' % s["smg"], "\t}"]
        next_side[0] += 1
    L += ["\t}"]
    return "\n".join(L) + "\n"


def all_same(mat):
    return {k: mat for k in ("+x", "-x", "+y", "-y", "+z", "-z")}


def light_entity(x, y, z, sid):
    return "\n".join([
        "entity", "{", '\t"id" "%d"' % sid,
        '\t"classname" "light"',
        '\t"origin" "%g %g %g"' % (x, y, z),
        '\t"_light" "%d %d %d %d"' % (LIGHT_RGB[0], LIGHT_RGB[1], LIGHT_RGB[2], LIGHT_B),
        '\t"_lightHDR" "-1 -1 -1 1"',
        '\t"_distance" "%d"' % LIGHT_DIST,
        '\t"spawnflags" "0"', "}", ""])


def build(mode, txt, tgts, next_id, next_side, rng):
    stats = {"mode": mode, "seed": SEED, "bay_u": BAY, "bays": [], "openings": {},
             "accessories": {}, "win_lights": 0, "brushes_removed": 0, "brushes_added": 0}
    repl = {}
    lights = []
    demo_seq = ["window", "shutter", "plain"]
    demo_i = [0]        # demo 模式跨面板的全局计数（早先用 (ti*3+bi)%3，三面各 1 开间时恒等于 0 → 全是窗）

    for ti, t in enumerate(tgts):
        bb = t["bbox"]
        x0, x1, y0, y1, z0, z1 = bb
        nax, out_v, ddir, aax = t["nax"], t["out_v"], t["ddir"], t["aax"]
        th = 16.0                                    # 原墙厚（三个面都是 16u）
        if aax == "x":
            a0, a1 = x0, x1
        else:
            a0, a1 = y0, y1
        length = a1 - a0
        n_bays = max(1, int(round(length / BAY)))
        edges = [a0 + length * k / n_bays for k in range(n_bays + 1)]
        pieces = []

        def nb_from(ax0, ax1, az0, az1, d0, d1):
            """深度 d 从街面量起（0=街面，正值入墙）"""
            c0, c1 = out_v + ddir * d0, out_v + ddir * d1
            if nax == "y":
                return [ax0, ax1, min(c0, c1), max(c0, c1), az0, az1]
            return [min(c0, c1), max(c0, c1), ax0, ax1, az0, az1]

        def add(ax0, ax1, az0, az1, d0, d1, mat_by_dir):
            if ax1 - ax0 < 0.6 or az1 - az0 < 0.6 or d1 - d0 < 0.6:
                return
            nb = nb_from(ax0, ax1, az0, az1, d0, d1)
            pieces.append(solid_text(next_id[0], t["sides"], bb, nb, mat_by_dir, next_side))
            next_id[0] += 1

        def outside(ax0, ax1, az0, az1, off, depth, mat):
            """街面外侧薄板：从街面向外 off 起，厚 depth（d 取负）"""
            nb = nb_from(ax0, ax1, az0, az1, -off - depth, -off)
            pieces.append(solid_text(next_id[0], t["sides"], bb, nb, all_same(mat), next_side))
            next_id[0] += 1

        for bi in range(n_bays):
            bx0, bx1 = edges[bi], edges[bi + 1]
            bw = bx1 - bx0
            r = rng.random()
            if mode == "demo":
                kind = demo_seq[demo_i[0] % 3]
                demo_i[0] += 1
            elif r < P_DOOR:
                kind = "door"
            elif r < P_DOOR + P_SHUTTER:
                kind = "shutter"
            elif r < P_DOOR + P_SHUTTER + P_WINDOW:
                kind = "window"
            else:
                kind = "plain"
            stats["bays"].append({"panel": ti, "bay": bi, "a0": round(bx0, 2),
                                  "a1": round(bx1, 2), "kind": kind, "roll": round(r, 4)})

            if kind == "plain":
                add(bx0, bx1, z0, min(z0 + 60.0, z1), 0.0, th, all_same(MAT_GRIME))
                add(bx0, bx1, min(z0 + 60.0, z1), z1, 0.0, th, all_same(MAT_WALL))
                continue

            if kind == "window":
                ow, oh, oz, depth = WIN_W, WIN_H, z0 + WIN_Z0, WIN_WALL_TH
            else:
                ow, oh, oz, depth = DOOR_W, DOOR_H, z0, th
            if bw < ow + 40:
                ow = max(48.0, bw - 40)
            oc = (bx0 + bx1) / 2
            ox0, ox1 = oc - ow / 2, oc + ow / 2
            oz1 = oz + oh

            for (ax0, ax1) in ((bx0, ox0), (ox1, bx1)):
                if ax0 >= ax1 - 0.6:
                    continue
                add(ax0, ax1, z0, z0 + 60.0, 0.0, depth, all_same(MAT_GRIME))
                add(ax0, ax1, z0 + 60.0, z1, 0.0, depth, all_same(MAT_WALL))
            if oz > z0 + 0.6:
                if oz > z0 + 60.0:
                    add(ox0, ox1, z0, z0 + 60.0, 0.0, depth, all_same(MAT_GRIME))
                    add(ox0, ox1, z0 + 60.0, oz, 0.0, depth, all_same(MAT_WALL))
                else:
                    add(ox0, ox1, z0, oz, 0.0, depth, all_same(MAT_GRIME))
            if oz1 < z1 - 0.6:
                add(ox0, ox1, oz1, z1, 0.0, depth, all_same(MAT_WALL))

            if kind == "window":
                add(ox0, ox1, oz, oz1, GLASS_D, GLASS_D + GLASS_T, all_same(MAT_GLASS))
                fr = 8.0
                for (ax0, ax1, az0, az1) in ((ox0, ox0 + fr, oz, oz1), (ox1 - fr, ox1, oz, oz1),
                                             (ox0 + fr, ox1 - fr, oz, oz + fr),
                                             (ox0 + fr, ox1 - fr, oz1 - fr, oz1)):
                    add(ax0, ax1, az0, az1, 0.0, GLASS_D, all_same(MAT_FRAME))
                cx, cz = (ox0 + ox1) / 2, (oz + oz1) / 2
                if nax == "y":
                    lights.append((cx, out_v + ddir * LIGHT_D, cz))
                else:
                    lights.append((out_v + ddir * LIGHT_D, cx, cz))
                stats["win_lights"] += 1
            elif kind == "door":
                add(ox0, ox1, oz, oz1, 8.0, 14.0, all_same(MAT_DOOR))
            else:
                add(ox0, ox1, oz, oz1, 8.0, 16.0, all_same(MAT_SHUTTER))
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
        for b in [b for b in stats["bays"] if b["panel"] == ti and b["kind"] == "window"]:
            if rng.random() < 0.25:
                cx = (b["a0"] + b["a1"]) / 2
                outside(cx - 24.0, cx + 24.0, z0 + 40.0, z0 + 80.0, 0.0, 16.0, MAT_AC)
                stats["accessories"]["ac"] = stats["accessories"].get("ac", 0) + 1

        repl[ti] = "".join(pieces)
        stats["brushes_removed"] += 1
        stats["brushes_added"] += len(pieces)

    out = txt
    for ti in sorted(repl.keys(), reverse=True):
        s, e = tgts[ti]["span"]
        out = out[:s] + repl[ti].rstrip("\n") + out[e:]

    if lights:
        blocks = [light_entity(x, y, z, next_id[0] + 10 * (i + 1))
                  for i, (x, y, z) in enumerate(lights)]
        out = W.append_top_level(out, blocks)

    stats["openings_total"] = sum(stats["openings"].values())
    stats["brush_delta"] = stats["brushes_added"] - stats["brushes_removed"]
    stats["side_delta"] = stats["brush_delta"] * 6
    return out, stats


def main():
    buf = open(BASE, "rb").read()
    txt = buf.decode("utf-8", "replace")
    spans = solid_spans(txt)
    tgts = []
    for si, (s, e) in enumerate(spans):
        blk = txt[s:e]
        sides = parse_sides(blk)
        if len(sides) != 6:
            continue
        bb = bbox_of_sides(sides)
        for t in TARGETS:
            if all(abs(bb[k] - t["bbox"][k]) < 1.0 for k in range(6)):
                tgts.append({"span": (s, e), "sides": sides, "bbox": bb,
                             "nax": t["nax"], "out_v": t["out_v"],
                             "ddir": t["ddir"], "aax": t["aax"]})
                break
    if len(tgts) != 3:
        raise RuntimeError("目标墙定位失败：命中 %d（期望 3）" % len(tgts))
    print("目标墙定位 OK：%d 个" % len(tgts))

    base_ents = len(re.findall(r'(?m)^entity[ \t]*$', txt))
    base_light = len(re.findall(r'"classname"\s+"light"', txt))
    base_solid = len(spans)
    base_side = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt))
    print("基座：实体 %d  light %d  solid %d  side %d" % (base_ents, base_light, base_solid, base_side))

    os.makedirs(OUT_DIR, exist_ok=True)
    summary = {}
    maxid = max(int(x) for x in re.findall(r'"id"\s+"(\d+)"', txt))
    for mode, fn in (("prob", "r552_sample_prob.vmf"), ("demo", "r552_sample_demo.vmf")):
        rng = random.Random(SEED)
        out, st = build(mode, txt, tgts, [maxid + 10], [6_000_000], rng)
        ents = len(re.findall(r'(?m)^entity[ \t]*$', out))
        lig = len(re.findall(r'"classname"\s+"light"', out))
        sol = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', out))
        sid = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out))
        br = out.count("{") - out.count("}")
        chk = [("顶层实体", ents, base_ents + st["win_lights"]),
               ("light", lig, base_light + st["win_lights"]),
               ("solid", sol, base_solid + st["brush_delta"]),
               ("side", sid, base_side + st["side_delta"]),
               ("花括号", br, 0)]
        bad = [c for c in chk if c[1] != c[2]]
        print("\n[%s] %s" % (mode, fn))
        for c in chk:
            print("  %-8s %-7d 期望 %-7d %s" % (c[0], c[1], c[2], "OK" if c[1] == c[2] else "!!不符"))
        print("  末尾 40 字符: %r" % out.rstrip()[-40:])
        if bad or not out.rstrip().endswith("}"):
            raise RuntimeError("[%s] 断言未过，拒绝落盘" % mode)
        p = os.path.join(OUT_DIR, fn)
        open(p, "w", encoding="utf-8", newline="\n").write(out)
        st["file"] = fn
        st["size"] = os.path.getsize(p)
        summary[mode] = st
        print("  开间:", [(b["panel"], b["bay"], b["kind"]) for b in st["bays"]])
        print("  开口 %s 合计 %d；窗内灯 %d" % (st["openings"], st["openings_total"], st["win_lights"]))
        print("  附件 %s" % st["accessories"])
        print("  brush Δ%+d  side Δ%+d" % (st["brush_delta"], st["side_delta"]))
        print("  已写 %s (%d B)" % (p, st["size"]))

    json.dump(summary, open(os.path.join(OUT_DIR, "r552_sample_stats.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\n汇总已写 r552_sample_stats.json")


if __name__ == "__main__":
    main()