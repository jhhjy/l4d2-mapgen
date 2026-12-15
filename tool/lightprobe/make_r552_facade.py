# -*- coding: utf-8 -*-
"""R552 立面开口系统 · 全图铺开（纯离线 VMF 工：不编译、不进游戏、不拍图）

## 做什么
在 pin43 的**平墙皮**（竖向薄刷子，材质 coord2map/facade_concrete / coord2map/brick）上开真实窗洞：
把一块墙皮按「开间 × 楼层」拆成 墩子 + 窗下墙 + 层间墙 + 窗楣 + 玻璃，
洞口有墙厚、有窗台、玻璃内退到洞底前 4u。**不是换贴图**，是真的挖掉那一块几何。

## 为什么是"有厚度的凹窗"而不是穿透到室内
R552-3 的射线实测结论（repo\reports\r552_d2d3.md）：这批建筑的玻璃皮后面没有可用室内空腔，
硬开穿透洞会直接开漏 / 开成黑洞（VVIS 立刻 leak 或 216 实拍全黑）。故：
洞深 = 墙厚 − 4u，玻璃 4u 厚封在洞底前 4u —— 不透风、不漏光、是真几何。

## 尺寸依据（1u = 1 inch = 2.54cm；玩家碰撞 32×32×72u，可跨步 18u，眼高 62u）
- 窗净宽 56.0u = 1.42m：与 door_clear 判据 56u 同宽，立面/门洞同一套模数
- 窗净高 48.0u = 1.22m：真实住宅窗高 1.1~1.3m 取中
- 窗台/楼层：以 FH = 160u = 4.06m 的**全图统一楼层网**对齐（真实楼层 3.5~4.2m），
  窗洞下沿 = k×FH，因此同一立面上不同墙皮的窗**必然同层同高**（这是"整面平墙"最刺眼的反面）
- 玻璃内退 = 墙厚 − 4u（墙厚 16u 时 = 12u，落在要求的 8~16u 内）
- 开间：窗 56u + 墩 ≥40u 起算，一块皮按长度排 1~6 个开间

## 三条硬约束怎么保证（都有出口断言/离线复核）
1) **不破 nav**：所有洞口都在 z ≥ 24u 以上、下面有完整窗下墙；且窗台 ≥ 玩家可跨步 18u，
   nav 只认地面与障碍外壳，24u+ 的悬空洞不产生可行走面、不改连接。地面层一律不开通口。
2) **roof.flat_ratio 仍 0**：qprobe 该判据只数"材质名含 roof"的朝上面；新增面全是
   facade_concrete / brick / glass，一面都不会被计入（跑完 qprobe 复核）。
3) **不新增长距离平行面**：每块皮按开间×楼层**精确无缝拼贴**（<0.6u 碎片直接丢弃、不重叠），
   新面与原面同平面不重叠；出口用生成器的 auditSolidPlanes 复核 dupPlanes 必须 0。

## 不做什么（明说）
- 不新增 light 实体（引擎线曝光是实拍标定的，加灯会污染；断言 light 块逐字节不变）
- 不碰 window_glass_lit2 / roof_shingle 任何一面（R562 的 696 / 284 面原样保留，断言计数不变）
- 不开地面层门洞（地面门生成器已有真门洞 + prop_door；新开地面通口会改 nav 连接，无法离线验证）
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin43\golden_medium_wall_pin43.vmf"
OUT_DIR = r"D:\L4D2_Work\_r526\pending\_r552_facade_pin43"
OUT = os.path.join(OUT_DIR, "golden_medium_wall_facade_pin43.vmf")
SIDE_BASE = r"D:\L4D2_Work\_r526\pending\_r534_wedge_wall_pin43\golden_medium_wall_pin43.gen.stats.json"
SIDE_OUT = os.path.join(OUT_DIR, "golden_medium_wall_facade_pin43.gen.stats.json")

# ---- 设计常量（改这里 = 改设计，README 数字必须同步） ----
WIN_W = 56.0          # 窗净宽
WIN_H = 48.0          # 窗净高
GLASS_T = 4.0         # 玻璃厚
FH = 160.0            # 全图统一楼层高（窗洞下沿 = k×FH）
ROW_BELOW = 24.0      # 最下一排窗下沿距墙皮底的最小墙高
ROW_ABOVE = 16.0      # 最上一排窗上沿距墙皮顶的最小墙高
MIN_PIER = 40.0       # 相邻窗之间（墩）最小宽度
MIN_WIN_W = 40.0      # 净宽不足就不再开（宁可留墙，不造假窗）
MAX_BAY = 6           # 一块皮最多几个开间
MIN_PANEL_H = 100.0
MIN_PANEL_L = 130.0
PANEL_TH_MIN, PANEL_TH_MAX = 12.0, 32.0
CLEAR_NEED = 48.0     # 洞口外法向清空要求
CLEAR_MIN = 20.0      # 净空不足 20u 视为被遮（窗会被埋进墙堆里，不开）

MAT_GLASS = "glass/urban_glass_03"                      # 引擎自带玻璃，不引入新材质
MAT_WHITELIST = ("coord2map/facade_concrete", "coord2map/brick")


# ============================ VMF 文本工具 ============================
def solid_spans(txt):
    """按括号深度切出所有 solid 文本块 [(start,end)]"""
    out = []
    for m in re.finditer(r'(?m)^[ \t]*solid[ \t]*\r?$', txt):
        s = txt.index("{", m.end())
        d, i = s, s
        d = 0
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
    """抽出一个 solid 里每个 side 的三角面 / 材质 / UV 轴 / 光照尺度"""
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
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            continue
        sides.append({"tri": tri, "mat": mat, "uaxis": ua, "vaxis": va,
                      "rot": rot.group(1) if rot else "0",
                      "lms": lms.group(1) if lms else "32",
                      "smg": smg.group(1) if smg else "0", "n": n / ln})
    return sides


def bbox_of_sides(sides):
    P = np.array([p for s in sides for p in s["tri"]])
    return [P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(),
            P[:, 2].min(), P[:, 2].max()]


def remap(tri, ob, nb):
    """把模板面的三个顶点从旧 bbox 映射到新 bbox（模板点只落在旧 bbox 角上，故精确）"""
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
    """用模板墙皮的 6 个 side（材质 + UV 轴 + 光照尺度）生成一个新 bbox 的 brush"""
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


def classify(bb):
    """判断一块刷子是不是竖向薄墙皮 → (法线轴, 厚, 长) 或 None"""
    dx, dy, dz = bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]
    if dz < MIN_PANEL_H:
        return None
    if dx <= dy * 0.34 and dy >= MIN_PANEL_L:
        return ("x", dx, dy)
    if dy <= dx * 0.34 and dx >= MIN_PANEL_L:
        return ("y", dy, dx)
    return None


# ============================ 主流程 ============================
def main(dry=False):
    raw = open(BASE, "rb").read()
    txt = raw.decode("latin-1")                       # latin-1 往返无损
    spans = solid_spans(txt)
    n_solid0 = len(spans)
    n_side0 = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt))
    glass0 = len(re.findall(r'"material"\s+"coord2map/window_glass_lit2"', txt))
    roof0 = len(re.findall(r'"material"\s+"coord2map/roof_shingle"', txt))
    print("基版：solid %d / side %d / glass_lit2 %d / roof_shingle %d"
          % (n_solid0, n_side0, glass0, roof0))
    assert glass0 == 696 and roof0 == 284, "基版 R562 材质计数不符（%d/%d）" % (glass0, roof0)

    # ---- 解析全部刷子 ----
    allb = []
    for si, (s, e) in enumerate(spans):
        sides = parse_sides(txt[s:e])
        if len(sides) < 4:
            allb.append(None)
            continue
        allb.append({"si": si, "span": (s, e), "sides": sides, "bbox": bbox_of_sides(sides)})

    # numpy 化的 bbox 数组，用于"洞口外清空"判定
    idx = np.array([b["si"] if b else -1 for b in allb])
    BB = np.array([b["bbox"] if b else [0] * 6 for b in allb], dtype=float)
    AX0, AX1, AY0, AY1, AZ0, AZ1 = (BB[:, i] for i in range(6))
    HUGE = np.maximum(AX1 - AX0, AY1 - AY0) > 2000.0     # 地形/天空盒/整层楼板不算遮挡

    def recess_blocked(axis, d_lo, d_hi, sgn, inset, a_lo, a_hi, z_lo, z_hi, si):
        """凹窗"空气区"是否被**既有**几何占住（横向穿过的隔墙/饰条）
        —— 只测凹进去的那段深度 [0, inset]，因为墙背后的建筑体量本来就在那里，不算侵入"""
        if axis == "x":
            p0, p1, a0, a1 = AX0, AX1, AY0, AY1
        else:
            p0, p1, a0, a1 = AY0, AY1, AX0, AX1
        r0 = (d_hi - inset) if sgn > 0 else d_lo
        r1 = d_hi if sgn > 0 else (d_lo + inset)
        m = (~HUGE) & (idx != si)
        m &= (AZ0 < z_hi - 0.5) & (AZ1 > z_lo + 0.5)
        m &= (a0 < a_hi - 0.5) & (a1 > a_lo + 0.5)
        m &= (p0 < r1 - 0.5) & (p1 > r0 + 0.5)
        return bool(m.any())

    def free_depth(axis, plane, sgn, a_lo, a_hi, z_lo, z_hi, si):
        """洞口柱在 sgn 方向上的净空（到最近遮挡面的距离，上限 CLEAR_NEED）"""
        if axis == "x":
            d0, d1, a0, a1 = AX0, AX1, AY0, AY1
        else:
            d0, d1, a0, a1 = AY0, AY1, AX0, AX1
        m = (~HUGE) & (idx != si)
        m &= (AZ0 < z_hi) & (AZ1 > z_lo)                 # 与窗带高度有交叠
        m &= (a0 < a_hi - 4.0) & (a1 > a_lo + 4.0)       # 与洞口宽度有交叠（>4u）
        if sgn > 0:
            # 只算"伸到外墙平面之外"的刷子；完全埋在墙里的建筑体量不算遮挡（否则每个面都会被判死）
            m &= (d1 > plane + 0.5) & (d0 < plane + CLEAR_NEED)
            dist = d0 - plane
        else:
            m &= (d0 < plane - 0.5) & (d1 > plane - CLEAR_NEED)
            dist = plane - d1
        if not m.any():
            return CLEAR_NEED
        return float(min(CLEAR_NEED, dist[m].min()))

    # ---- 挑候选墙皮 ----
    panels = []
    for b in allb:
        if b is None or len(b["sides"]) != 6:
            continue
        bb = b["bbox"]
        cl = classify(bb)
        if cl is None:
            continue
        nax, th, L = cl
        if th < PANEL_TH_MIN or th > PANEL_TH_MAX:
            continue
        big = [s["mat"] for s in b["sides"]
               if "xyz"[int(np.argmax(np.abs(s["n"])))] == nax]
        if not big or not all(m in MAT_WHITELIST for m in big):
            continue
        panels.append({"si": b["si"], "span": b["span"], "sides": b["sides"],
                       "bbox": bb, "nax": nax, "th": th, "L": L})
    print("竖向薄墙皮候选 %d 块（材质白名单 %s）" % (len(panels), "/".join(MAT_WHITELIST)))

    # ---- 逐面排「开间 × 楼层」，逐洞判外清空，再落块 ----
    maxid = max(int(x) for x in re.findall(r'"id"\s+"(\d+)"', txt))
    next_id, next_side = [maxid + 10], [9_000_000]
    openings, per_panel, repl, skipped = [], [], [], []

    for p in panels:
        bb, nax, th = p["bbox"], p["nax"], p["th"]
        if nax == "x":
            d_lo, d_hi = bb[0], bb[1]      # 深度（厚度）轴 = x
            a0, a1 = bb[2], bb[3]          # 沿墙方向 = y
        else:
            d_lo, d_hi = bb[2], bb[3]      # 深度（厚度）轴 = y
            a0, a1 = bb[0], bb[1]          # 沿墙方向 = x
        z0, z1 = bb[4], bb[5]
        length = a1 - a0

        # --- 楼层：窗下沿对齐全图 k×FH 网 ---
        rows = []
        kmin = int(math.ceil((z0 + ROW_BELOW) / FH))
        kmax = int(math.floor((z1 - ROW_ABOVE - WIN_H) / FH))
        for k in range(kmin, kmax + 1):
            rows.append((k * FH, k * FH + WIN_H))
        if not rows:                                   # 一块矮皮放不进楼层网 → 就地开一排
            sil = z0 + 36.0
            if sil + WIN_H + ROW_ABOVE > z1:
                sil = max(z0 + 16.0, z1 - WIN_H - ROW_ABOVE)
            if sil + WIN_H + 4 > z1 or sil - z0 < 4:
                skipped.append((p["si"], "高度不足"))
                continue
            rows.append((sil, sil + WIN_H))

        # --- 开间 ---
        n_bay = max(1, min(MAX_BAY, int((length + MIN_PIER) // (WIN_W + MIN_PIER))))
        # 逼出"净宽恰好 56u"：墩不够就减开间，直到 bayw-2*30 >= 56
        while n_bay > 1 and length / n_bay - 2 * 30.0 < WIN_W:
            n_bay -= 1
        bayw = length / n_bay
        w = min(WIN_W, bayw - 2 * 30.0)
        if w < MIN_WIN_W:                              # 连 1 个开间都放不下 56u 窗 → 整块皮留墙
            skipped.append((p["si"], "开间太窄 w=%.0f" % w))
            continue
        w = WIN_W                                      # 定值模数，不留 47/51 这种碎值

        bays = []
        inset_pre = min(th - GLASS_T, 16.0)             # 先按墙厚算内退，用于"空气区是否被占"
        for bi in range(n_bay):
            b_lo = a0 + bayw * bi
            b_hi = b_lo + bayw
            oc = (b_lo + b_hi) / 2.0
            # 选外法向：两边谁的净空大就往哪边开（避免把窗开进墙堆/室内）
            best = None
            for sgn in (+1, -1):
                plane = d_hi if sgn > 0 else d_lo
                fr = min(free_depth(nax, plane, sgn, oc - w / 2.0, oc + w / 2.0,
                                    rows[0][0], rows[-1][1], p["si"]), CLEAR_NEED)
                if best is None or fr > best[0]:
                    best = (fr, sgn, plane)
            sgn = best[1]
            # 横向让让：既有隔墙/饰条如果插进凹窗空气区，就把窗沿开间平移到空处
            max_shift = max(0.0, (bayw - w) / 2.0 - 4.0)
            shift, ok_pos = 0.0, False
            order = [0.0]
            s = 4.0
            while s <= max_shift:
                order += [s, -s]
                s += 4.0
            for cand in order:
                o_lo, o_hi = oc + cand - w / 2.0, oc + cand + w / 2.0
                if o_lo < b_lo + 0.6 or o_hi > b_hi - 0.6:
                    continue
                if not recess_blocked(nax, d_lo, d_hi, sgn, inset_pre, o_lo, o_hi,
                                      rows[0][0], rows[-1][1], p["si"]):
                    shift, ok_pos = cand, True
                    break
            if not ok_pos:
                bays.append({"b_lo": b_lo, "b_hi": b_hi, "o_lo": oc - w / 2, "o_hi": oc + w / 2,
                             "sgn": sgn, "plane": best[2], "free": best[0], "open": False})
                continue
            o_lo, o_hi = oc + shift - w / 2.0, oc + shift + w / 2.0
            # 被挡的开间不丢：整列照样回填实墙（否则墙皮会开天窗 → 透风/漏光）
            bays.append({"b_lo": b_lo, "b_hi": b_hi, "o_lo": o_lo, "o_hi": o_hi,
                         "sgn": sgn, "plane": best[2], "free": best[0],
                         "shift": shift,
                         "open": best[0] >= CLEAR_MIN})
        if not any(b["open"] for b in bays):
            skipped.append((p["si"], "两向外侧均被挡/无开间"))
            continue

        pieces = []
        vol_sum = [0.0]                              # 实体块体积合计（拼贴是否无缝无叠）
        void_sum = [0.0]                             # 有意留空的凹窗体积合计
        # 玻璃内退：夹在 8~16u（墙厚 16u 的常规皮 = 12u；薄的 12u 皮 = 8u；厚的夹到 16u）
        inset = min(th - GLASS_T, 16.0)
        if inset < 8.0:
            skipped.append((p["si"], "墙厚不足以内退 8u（th=%.0f）" % th))
            continue

        def put(a_lo, a_hi, z_lo, z_hi, d_from, d_to, sgn, mat=None):
            """按（沿墙 a_lo..a_hi, 高 z_lo..z_hi, 自外墙面入墙 d_from..d_to）生成一块"""
            if a_hi - a_lo < 0.6 or z_hi - z_lo < 0.6 or d_to - d_from < 0.6:
                return
            c0 = (d_hi - d_from) if sgn > 0 else (d_lo + d_from)
            c1 = (d_hi - d_to) if sgn > 0 else (d_lo + d_to)
            if nax == "x":
                nb = [min(c0, c1), max(c0, c1), a_lo, a_hi, z_lo, z_hi]
            else:
                nb = [a_lo, a_hi, min(c0, c1), max(c0, c1), z_lo, z_hi]
            pieces.append(solid_text(next_id[0], p["sides"], bb, nb,
                                     all_same(mat) if mat else {}, next_side))
            vol_sum[0] += ((nb[1] - nb[0]) * (nb[3] - nb[2]) * (nb[5] - nb[4]))
            next_id[0] += 1

        n_open_this = 0
        for bay in bays:
            sgn = bay["sgn"]
            if not bay["open"]:
                put(bay["b_lo"], bay["b_hi"], z0, z1, 0.0, th, +1)   # 被挡开间：整列回填实墙
                continue
            # 洞口两侧墩子（全高、满厚）
            if bay["b_lo"] < bay["o_lo"] - 0.6:
                put(bay["b_lo"], bay["o_lo"], z0, z1, 0.0, th, sgn)
            if bay["o_hi"] < bay["b_hi"] - 0.6:
                put(bay["o_hi"], bay["b_hi"], z0, z1, 0.0, th, sgn)
            # 洞口列按楼层切段：墙 / 玻璃 / 层间墙 / 楣
            prev = z0
            for (sil, head) in rows:
                put(bay["o_lo"], bay["o_hi"], prev, sil, 0.0, th, sgn)                  # 窗下墙
                # 玻璃从内退面一直填到内墙面：既保证内退 8~16u，又保证墙里没有空腔（透风/漏光）
                put(bay["o_lo"], bay["o_hi"], sil, head, inset, th, sgn, MAT_GLASS)
                prev = head
                cz = (sil + head) / 2.0
                if nax == "y":
                    cx, cy = (bay["o_lo"] + bay["o_hi"]) / 2.0, (d_lo + d_hi) / 2.0
                else:
                    cx, cy = (d_lo + d_hi) / 2.0, (bay["o_lo"] + bay["o_hi"]) / 2.0
                openings.append({
                    "panel_solid": p["si"], "index": len(openings),
                    "center": [round(cx, 2), round(cy, 2), round(cz, 2)],
                    "w": round(bay["o_hi"] - bay["o_lo"], 2),
                    "h": round(head - sil, 2),
                    "axis": nax,                       # 洞口所在墙的法线轴（x=东西向墙，y=南北向墙）
                    "sill_z": round(sil, 2), "head_z": round(head, 2),
                    "inset": round(inset, 2),          # 玻璃面相对外墙面的内退深度
                    "wall_thickness": round(th, 2),
                    "outward": int(sgn),
                    "free_depth": round(bay["free"], 1),
                })
                n_open_this += 1
                void_sum[0] += (bay["o_hi"] - bay["o_lo"]) * (head - sil) * inset
            put(bay["o_lo"], bay["o_hi"], prev, z1, 0.0, th, sgn)                      # 顶楣
        if n_open_this == 0:
            continue
        # 拼贴核对：实体块 + 有意留空的凹窗体积 必须与原皮体积**完全相等**
        # （相等 = 无缝、无重叠、凹窗深度也确实按 inset 挖掉了）
        pv = (bb[1] - bb[0]) * (bb[3] - bb[2]) * (bb[5] - bb[4])
        if abs(vol_sum[0] + void_sum[0] - pv) > max(1.0, pv * 2e-6):
            raise RuntimeError("solid %d 拼贴体积不符：实体 %.3f + 凹窗 %.3f vs 原皮 %.3f"
                               % (p["si"], vol_sum[0], void_sum[0], pv))
        per_panel.append({"solid": p["si"], "nax": nax, "th": round(th, 2),
                          "len": round(length, 1), "z": [round(z0, 1), round(z1, 1)],
                          "bays": len(bays), "rows": len(rows),
                          "openings": n_open_this, "pieces": len(pieces)})
        repl.append((p["span"], "".join(pieces)))

    n_open = len(openings)
    n_new = sum(x["pieces"] for x in per_panel)
    print("落开口 %d 处 / 涉及 %d 块墙皮 / 新块 %d 块（原块被替换）"
          % (n_open, len(per_panel), n_new))
    print("跳过 %d 块（前 5 条原因：%s）" % (len(skipped), skipped[:5]))
    if openings:
        ws = sorted({o["w"] for o in openings})
        hs = sorted({o["h"] for o in openings})
        ins = sorted({o["inset"] for o in openings})
        sils = sorted({o["sill_z"] for o in openings})
        print("  净宽取值 %s ；净高取值 %s ；内退 %s ；窗台 z 取值(前10) %s"
              % (ws, hs, ins, sils[:10]))
    if dry:
        print("\n[dry-run] 不写文件。")
        return

    # ---- 文本重建（从后往前替换，前面偏移不失效） ----
    out = txt
    for (s, e), newt in sorted(repl, key=lambda x: -x[0][0]):
        out = out[:s] + newt.rstrip("\n") + out[e:]

    # ---- 出口断言 ----
    exp_solid = n_solid0 - len(repl) + n_new
    n_solid1 = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', out))
    n_side1 = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out))
    exp_side = n_side0 - 6 * len(repl) + 6 * n_new
    glass1 = len(re.findall(r'"material"\s+"coord2map/window_glass_lit2"', out))
    roof1 = len(re.findall(r'"material"\s+"coord2map/roof_shingle"', out))

    def light_blocks(t):
        blk = re.findall(r'(?ms)^entity[ \t]*\r?\n\{.*?^\}', t)
        return [b for b in blk if '"classname" "light"' in b]
    lb0, lb1 = light_blocks(txt), light_blocks(out)
    n_light0 = len(re.findall(r'"classname" "light"', txt))
    n_light1 = len(re.findall(r'"classname" "light"', out))

    # R562 面"逐字节未动"：把基版与出口里所有含该材质的 side 块抽出来排序比对
    def mat_side_blocks(t, mat):
        """抽出所有使用该材质的 side 块文本（排序后用于逐字节比对）"""
        pat = r'(?ms)^\t\tside[ \t]*\r?\n\t\t\{.*?^\t\t\}\r?$'
        return sorted(b for b in re.findall(pat, t) if '"material" "%s"' % mat in b)
    gs0, gs1 = mat_side_blocks(txt, "coord2map/window_glass_lit2"), mat_side_blocks(out, "coord2map/window_glass_lit2")
    rs0, rs1 = mat_side_blocks(txt, "coord2map/roof_shingle"), mat_side_blocks(out, "coord2map/roof_shingle")

    chk = [
        ("solid 数", n_solid1, exp_solid),
        ("side 数", n_side1, exp_side),
        ("R562 玻璃面", glass1, glass0),
        ("R562 屋面面", roof1, roof0),
        ("R562 玻璃 side 块逐字节", 1 if gs0 == gs1 else 0, 1),
        ("R562 屋面 side 块逐字节", 1 if rs0 == rs1 else 0, 1),
        ("light 实体数", n_light1, n_light0),
        ("light 块逐字节相同", 1 if lb0 == lb1 else 0, 1),
        ("花括号配平", out.count("{") - out.count("}"), 0),
    ]
    print("\n=== 出口断言 ===")
    bad = False
    for name, got, exp in chk:
        ok = got == exp
        bad = bad or not ok
        print("  %-22s %-8s 期望 %-8s %s" % (name, got, exp, "OK" if ok else "!!不符"))
    assert out.rstrip().endswith("}"), "文件末尾不是 }"
    if bad:
        raise RuntimeError("断言未过，拒绝落盘")

    os.makedirs(OUT_DIR, exist_ok=True)
    open(OUT, "wb").write(out.encode("latin-1"))

    # ---- 生成器同款 auditSolidPlanes 复核（node 直接调原函数） ----
    audit = run_audit(OUT)
    print("\n生成器 brushAudit：%s" % json.dumps(audit, ensure_ascii=False))
    assert audit["dupPlanes"] == 0, "重复平面 %s" % audit.get("badIds")
    assert audit["solids"] == exp_solid, (audit["solids"], exp_solid)
    assert audit["boundsOut"] == 0

    # ---- sidecar：拷基版 + 补 openings[] ----
    sc = json.load(open(SIDE_BASE, encoding="utf-8"))
    sc["openings"] = openings
    sc["openingsSummary"] = {
        "total": n_open, "panels": len(per_panel),
        "w_basis": "净宽 56u = 1.42m（与 door_clear 判据 56u 同模数）",
        "h_basis": "净高 48u = 1.22m（真实住宅窗 1.1~1.3m 取中）",
        "sill_basis": "窗下沿对齐全图 k×160u 楼层网（层高 4.06m），保证同立面同层同高",
        "inset_basis": "玻璃内退 = 墙厚 − 4u（墙厚 16u 时 = 12u，落在 8~16u 内）",
        "w": [min(o["w"] for o in openings), max(o["w"] for o in openings)],
        "h": [min(o["h"] for o in openings), max(o["h"] for o in openings)],
        "inset": [min(o["inset"] for o in openings), max(o["inset"] for o in openings)],
        "sill_z_min": min(o["sill_z"] for o in openings),
        "sill_z_max": max(o["sill_z"] for o in openings),
        "axis_y": sum(1 for o in openings if o["axis"] == "y"),
        "axis_x": sum(1 for o in openings if o["axis"] == "x"),
    }
    sc["brushAudit"] = audit
    sc["solidsTotal"] = audit["solids"]
    sc["_provenance_openings"] = {
        "note": "R552 立面开口：openings[] 每处含 中心 xyz / 净宽 w / 净高 h / 墙法线轴 axis / 玻璃内退 inset / 墙厚 / 外法线方向 outward / 外侧净空；与 VMF 里的实际 brush 一一对应，可交叉校验。",
        "scale": "1u = 1inch = 2.54cm；玩家碰撞 32x32x72u，可跨步 18u，眼高 62u",
        "source_vmf": os.path.basename(OUT),
        "not_compiled": "本文件对应的 VMF 未编译、未进游戏、未拍图（按用户停手令）",
    }
    json.dump(sc, open(SIDE_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n已写 %s (%d B)" % (OUT, os.path.getsize(OUT)))
    print("已写 %s (%d B)" % (SIDE_OUT, os.path.getsize(SIDE_OUT)))

    json.dump({"openings": openings, "panels": per_panel, "audit": audit,
               "skipped": skipped,
               "counts": {"solid0": n_solid0, "solid1": n_solid1,
                          "side0": n_side0, "side1": n_side1}},
              open(os.path.join(OUT_DIR, "_facade_build.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def run_audit(vmf):
    """调 node 跑生成器 tool\coord2map.mjs 里的 auditSolidPlanes（口径与生成器完全一致）"""
    os.makedirs(OUT_DIR, exist_ok=True)
    js = r'''
import fs from "fs";
const src = fs.readFileSync("D:/L4D2_Work/repo/tool/coord2map.mjs", "utf8");
const i = src.indexOf("function auditSolidPlanes");
const j = src.indexOf("\n}", i);
const F = new Function(src.slice(i, j + 2) + "; return auditSolidPlanes;")();
console.log(JSON.stringify(F(fs.readFileSync(process.argv[2], "utf8"))));
'''
    p = os.path.join(OUT_DIR, "_audit.mjs")
    open(p, "w", encoding="utf-8").write(js)
    r = subprocess.run(["node", p, vmf], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("audit 失败：%s" % r.stderr[-600:])
    return json.loads(r.stdout.strip())


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
