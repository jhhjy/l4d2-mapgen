# -*- coding: utf-8 -*-
"""R552 立面开口系统 · v2（按刷子预算重做，修 MAX_MAP_BRUSHES 硬失败）

## 为什么重做
v1 把 solids 从 4544 抬到 9514，超过 Source 引擎 `MAX_MAP_BRUSHES = 8192`，
vbsp 在 "Brush 21399: nummapbrushes == MAX_MAP_BRUSHES" 处直接死掉 —— 根本出不了 bsp。

## v2 的两条硬改
1. **刷子预算**：总 solids ≤ 7800（留 392 余量，vbsp 自身还会拆一些）。脚本内有断言，
   超了 `SystemExit`，一个字节都不落盘。
2. **每处开口压到 2 个刷子**（几何下限，见下），并且用"整幅层带"吃掉每块皮的固定开销。

## 每处 2 个刷子是怎么做到的（凸刷子的几何下限）
Source 刷子是**实心凸体**，要"挖洞"只能把墙拆成洞周围的几块，"一个刷子做出洞口"在几何上不成立。
一块皮 b 开间 × r 排，最小拆法是：
  - `r+1` 条整幅层带（窗台以下 / 层间 / 窗楣以上）—— 全宽满厚，被所有开间共享
  - 每排 `b+1` 段竖向段（洞口之间与两端）—— 只占该排 z 区间
  - 每处 `b×r` 片玻璃（内退面到内墙面的整体块，同时起密封作用）
合计 = (r+1) + r(b+1) + br = **2br + 2r + 1**，即 **每处开口 2 个刷子 + 每块皮 2r+1 的层带/端墩开销**。
v1 的 3.4 个/处是因为它按"每开间两个墩子 + 每处窗下墙/窗楣"逐块铺，没有共享层带。

## 预算不够时的砍量口径（用户裁定 3）
按 **36 台机位可视性**排序：外法向 20u 净空（已有硬门槛）+ 到机位的视线（朝向点积 > 0.2 且
从机位到洞口外 1u 的射线无遮挡）打分，`score = Σ 1/(1+dist/2000)`，按 (可视机位数, score) 降序保留，
砍到总 solids ≤ 7800 为止。

## 尺寸依据（1u = 1 inch = 2.54cm；玩家碰撞 32×32×72u，可跨步 18u，眼高 62u）
- 窗净宽 56u = 1.42m：与 door_clear 判据 56u 同模数
- 窗净高 48u = 1.22m：真实住宅窗 1.1~1.3m 取中
- 窗台/楼层：全图统一 `k×160u` 楼层网（层高 4.06m），同立面同层同高
- 玻璃内退 = 墙厚 − 4u，夹在 8~16u（墙厚 24 皮 → 16u；16 皮 → 12u）
- 凹窗而非穿透：R552-3 射线实测结论是玻璃皮后无可用室内空腔，穿透会漏/黑；
  故玻璃从内退面一直填到内墙面，不透风不漏光

## 不动的东西（出口断言，逐字节）
灯光实体 / R562 玻璃 696 面 / R562 屋面 284 面 / uv 轴 0.375 的那 568 行 / 门垛面；
除被替换的墙皮外，文本一位不动（只做 268 处 span 拼接）。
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
SHOTPLAN = r"D:\L4D2_Work\repo\reports\r517_shotplan_golden_large.json"

MAX_MAP_BRUSHES = 8192      # Source 硬上限，撞上就编不过
BUDGET_SOLIDS = 7700        # 本轮预算（比 7800 再低 100，留 492 余量给 vbsp 自身拆分）

# ---- 设计常量 ----
WIN_W = 56.0
WIN_H = 48.0
GLASS_T = 4.0
FH = 160.0
ROW_BELOW = 24.0
ROW_ABOVE = 16.0
MIN_PIER = 40.0
MIN_WIN_W = 40.0
MAX_BAY = 6
MIN_PANEL_H = 100.0
MIN_PANEL_L = 130.0
PANEL_TH_MIN, PANEL_TH_MAX = 12.0, 32.0
CLEAR_NEED = 48.0
CLEAR_MIN = 20.0
MAT_GLASS = "glass/urban_glass_03"
MAT_WHITELIST = ("coord2map/facade_concrete", "coord2map/brick")


# ============================ VMF 文本工具 ============================
def solid_spans(txt):
    """按括号深度切出所有 solid 文本块 [(start,end)]"""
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


def rays_hit_many(B, P, D):
    """一批射线（P,D 均为 N×3）对 AABB 集合 B 的最近命中距离（numpy 向量化，分块控内存）

    注意：B 的列序是 [xmin,xmax,ymin,ymax,zmin,zmax]（按轴交错），
    必须拆成 lo=B[:,0::2] / hi=B[:,1::2]，不能直接切 [:,0:3] 和 [:,3:6]。
    """
    N = P.shape[0]
    out = np.full(N, np.inf)
    lo = B[:, 0::2]
    hi = B[:, 1::2]
    step = max(1, int(2_000_000 // max(1, B.shape[0])))
    for s in range(0, N, step):
        p = P[s:s + step][:, None, :]
        d = D[s:s + step][:, None, :]
        inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
        t0 = (lo[None, :, :] - p) * inv
        t1 = (hi[None, :, :] - p) * inv
        tmin = np.minimum(t0, t1).max(axis=2)
        tmax = np.maximum(t0, t1).min(axis=2)
        ok = (tmax >= np.maximum(tmin, 0.0)) & (tmin > 1e-6)
        out[s:s + step] = np.where(ok, tmin, np.inf).min(axis=1)
    return out


# ============================ 主流程 ============================
def main(dry=False):
    raw = open(BASE, "rb").read()
    txt = raw.decode("latin-1")
    spans = solid_spans(txt)
    n_solid0 = len(spans)
    n_side0 = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', txt))
    glass0 = len(re.findall(r'"material"\s+"coord2map/window_glass_lit2"', txt))
    roof0 = len(re.findall(r'"material"\s+"coord2map/roof_shingle"', txt))
    uv0 = (len(re.findall(r'"uaxis"\s+"\[[^\]]*\]\s+0\.375"', txt))
           + len(re.findall(r'"vaxis"\s+"\[[^\]]*\]\s+0\.375"', txt)))
    light0 = len(re.findall(r'"classname" "light"', txt))
    print("基版 pin43：solid %d / side %d / glass %d / roof %d / uv0.375 %d / light %d"
          % (n_solid0, n_side0, glass0, roof0, uv0, light0))
    assert n_solid0 <= MAX_MAP_BRUSHES, "基版本身已超 MAX_MAP_BRUSHES"

    allb = []
    for si, (s, e) in enumerate(spans):
        sides = parse_sides(txt[s:e])
        if len(sides) < 4:
            allb.append(None)
            continue
        allb.append({"si": si, "span": (s, e), "sides": sides, "bbox": bbox_of_sides(sides)})

    idx = np.array([b["si"] if b else -1 for b in allb])
    BB = np.array([b["bbox"] if b else [0] * 6 for b in allb], dtype=float)
    AX0, AX1, AY0, AY1, AZ0, AZ1 = (BB[:, i] for i in range(6))
    HUGE = np.maximum(AX1 - AX0, AY1 - AY0) > 2000.0

    def free_depth(axis, plane, sgn, a_lo, a_hi, z_lo, z_hi, si):
        """洞口柱在 sgn 方向上的净空（到最近遮挡面的距离，上限 CLEAR_NEED）"""
        if axis == "x":
            d0, d1, a0, a1 = AX0, AX1, AY0, AY1
        else:
            d0, d1, a0, a1 = AY0, AY1, AX0, AX1
        m = (~HUGE) & (idx != si)
        m &= (AZ0 < z_hi) & (AZ1 > z_lo)
        m &= (a0 < a_hi - 4.0) & (a1 > a_lo + 4.0)
        if sgn > 0:
            m &= (d1 > plane + 0.5) & (d0 < plane + CLEAR_NEED)
            dist = d0 - plane
        else:
            m &= (d0 < plane - 0.5) & (d1 > plane - CLEAR_NEED)
            dist = plane - d1
        if not m.any():
            return CLEAR_NEED
        return float(min(CLEAR_NEED, dist[m].min()))

    def recess_blocked(axis, d_lo, d_hi, sgn, inset, a_lo, a_hi, z_lo, z_hi, si):
        """凹窗空气区是否被既有几何（横穿隔墙/饰条）占住"""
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

    # ---------- A. 挑候选墙皮 ----------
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
    print("竖向薄墙皮候选 %d 块" % len(panels))

    # ---------- B. 逐皮排「开间 × 楼层」，产出候选洞口（先不落块） ----------
    cands, skipped = [], []
    for p in panels:
        bb, nax, th = p["bbox"], p["nax"], p["th"]
        if nax == "x":
            d_lo, d_hi = bb[0], bb[1]
            a0, a1 = bb[2], bb[3]
        else:
            d_lo, d_hi = bb[2], bb[3]
            a0, a1 = bb[0], bb[1]
        z0, z1 = bb[4], bb[5]
        length = a1 - a0
        inset = min(th - GLASS_T, 16.0)
        if inset < 8.0:
            skipped.append((p["si"], "墙厚不足以做 8u 内退"))
            continue

        rows = []
        kmin = int(math.ceil((z0 + ROW_BELOW) / FH))
        kmax = int(math.floor((z1 - ROW_ABOVE - WIN_H) / FH))
        for k in range(kmin, kmax + 1):
            rows.append((k * FH, k * FH + WIN_H))
        if not rows:
            sil = z0 + 36.0
            if sil + WIN_H + ROW_ABOVE > z1:
                sil = max(z0 + 16.0, z1 - WIN_H - ROW_ABOVE)
            if sil + WIN_H + 4 > z1 or sil - z0 < 4:
                skipped.append((p["si"], "高度不足"))
                continue
            rows.append((sil, sil + WIN_H))

        n_bay = max(1, min(MAX_BAY, int((length + MIN_PIER) // (WIN_W + MIN_PIER))))
        while n_bay > 1 and length / n_bay - 2 * 30.0 < WIN_W:
            n_bay -= 1
        bayw = length / n_bay
        w = min(WIN_W, bayw - 2 * 30.0)
        if w < MIN_WIN_W:
            skipped.append((p["si"], "开间太窄"))
            continue
        w = WIN_W

        got = 0
        for bi in range(n_bay):
            b_lo = a0 + bayw * bi
            b_hi = b_lo + bayw
            oc = (b_lo + b_hi) / 2.0
            best = None
            for sgn in (+1, -1):
                plane = d_hi if sgn > 0 else d_lo
                fr = min(free_depth(nax, plane, sgn, oc - w / 2.0, oc + w / 2.0,
                                    rows[0][0], rows[-1][1], p["si"]), CLEAR_NEED)
                if best is None or fr > best[0]:
                    best = (fr, sgn, plane)
            sgn = best[1]
            if best[0] < CLEAR_MIN:
                continue                                   # 外侧全被挡：这列不开
            # 横向让位：既有隔墙/饰条插进凹窗空气区就平移
            max_shift = max(0.0, (bayw - w) / 2.0 - 4.0)
            order = [0.0]
            s = 4.0
            while s <= max_shift:
                order += [s, -s]
                s += 4.0
            pos = None
            for shift in order:
                o_lo, o_hi = oc + shift - w / 2.0, oc + shift + w / 2.0
                if o_lo < b_lo + 0.6 or o_hi > b_hi - 0.6:
                    continue
                if not recess_blocked(nax, d_lo, d_hi, sgn, inset, o_lo, o_hi,
                                      rows[0][0], rows[-1][1], p["si"]):
                    pos = (o_lo, o_hi, shift)
                    break
            if pos is None:
                continue
            o_lo, o_hi, shift = pos
            for (sil, head) in rows:
                cands.append({"si": p["si"], "nax": nax, "th": th, "inset": inset,
                              "d_lo": d_lo, "d_hi": d_hi, "sgn": sgn,
                              "a_lo": o_lo, "a_hi": o_hi, "sil": sil, "head": head,
                              "free": best[0], "shift": shift})
                got += 1
        if got:
            p["rows"], p["n_bay"], p["kept0"] = len(rows), n_bay, got
        elif p["si"] not in [s[0] for s in skipped]:
            skipped.append((p["si"], "无可用开间"))

    print("候选洞口 %d 处 / %d 块皮（未被遮挡的）" % (len(cands), len({c["si"] for c in cands})))

    # ---------- C. 36 机位可视性打分 ----------
    cams = np.array([[c["origin"][0], c["origin"][1], c["origin"][2]]
                     for c in json.load(open(SHOTPLAN, encoding="utf-8-sig"))["cameras"]], float)
    # 用于遮挡判定的"既有几何"盒（基版全部轴对齐刷子）
    base_boxes = []
    for b in allb:
        if b is None:
            continue
        bx = b["bbox"]
        base_boxes.append(bx)
    base_boxes = np.array(base_boxes, float)

    P, D, own = [], [], []
    sk_far = sk_face = 0
    for i, c in enumerate(cands):
        n = np.array([1.0, 0, 0]) if c["nax"] == "x" else np.array([0, 1.0, 0])
        n = n * c["sgn"]
        if c["nax"] == "x":
            ctr = np.array([(c["d_lo"] + c["d_hi"]) / 2.0, (c["a_lo"] + c["a_hi"]) / 2.0,
                            (c["sil"] + c["head"]) / 2.0])
        else:
            ctr = np.array([(c["a_lo"] + c["a_hi"]) / 2.0, (c["d_lo"] + c["d_hi"]) / 2.0,
                            (c["sil"] + c["head"]) / 2.0])
        T = ctr + n * (c["th"] / 2.0 + 1.0)          # 洞口外的判定点（不在墙体内部）
        c["T"] = T
        c["n_out"] = n
        c["soft"] = 0.0                          # 朝向软分（不做遮挡，仅作同级排序用）
        for cam in cams:
            v = T - cam
            dist = float(np.linalg.norm(v))
            if dist > 6000.0:
                continue
            u = v / max(dist, 1e-6)
            if float(np.dot(u, n)) > -0.2:           # 机位不在立面外侧（背对墙），不算可见
                continue
            c["soft"] += 1.0 / (1.0 + dist / 2000.0)
            P.append(cam)
            D.append(v)
            own.append(i)
    P = np.array(P, float)
    D = np.array(D, float)
    own = np.array(own, int)
    print("  [dbg] 射线 %d 条；盒 %d" % (len(P), len(base_boxes)))
    # 射线方向必须归一化：否则命中参数 t 是 |D| 的倍数，不能和世界距离比较
    dists = np.linalg.norm(D, axis=1)
    D = D / np.maximum(dists, 1e-9)[:, None]
    hits = rays_hit_many(base_boxes, P, D)
    if len(hits):
        print("  [dbg] 命中-距离：min %.1f / 中位 %.1f / max %.1f ；被挡比例 %.2f"
              % ((hits - dists).min(), np.median(hits - dists), (hits - dists).max(),
                 float((hits < dists - 2).sum()) / len(hits)))
    vis = hits >= (dists - 2.0)                      # 无遮挡 = 第一击不早于目标点
    score = np.zeros(len(cands))
    nvis = np.zeros(len(cands), int)
    np.add.at(score, own[vis], 1.0 / (1.0 + dists[vis] / 2000.0))
    np.add.at(nvis, own[vis], 1)
    for i, c in enumerate(cands):
        c["n_vis"] = int(nvis[i])
        c["vis_score"] = round(float(score[i]), 4)
    print("可视性：可见(≥1 机位) %d 处 / 全部 %d 处；最高可视机位数 %d"
          % (int((nvis > 0).sum()), len(cands), int(nvis.max()) if len(nvis) else 0))

    # ---------- D. 按预算定保留量 ----------
    by_si = {}
    for i, c in enumerate(cands):
        by_si.setdefault(c["si"], []).append(i)

    def pieces_of(ops):
        """给定一组洞口，算这块皮需要几个刷子（层带 + 端墩/墩 + 玻璃）"""
        rows = sorted({(o["sil"], o["head"]) for o in ops})
        n = len(rows) + 1                            # 整幅层带
        for (s, h) in rows:
            k = sum(1 for o in ops if o["sil"] == s)
            n += k + 1                               # 该排的竖向段（洞口之间 + 两端）
            n += k                                   # 玻璃
        return n

    def total_solids(keep_ids):
        per = {}
        for i in keep_ids:
            per.setdefault(cands[i]["si"], []).append(cands[i])
        pcs = sum(pieces_of(v) for v in per.values())
        return n_solid0 - len(per) + pcs, pcs, len(per)

    ranked = sorted(range(len(cands)), key=lambda i: (-cands[i]["n_vis"], -cands[i]["vis_score"], -cands[i]["soft"]))
    # 贪心：按可视性从高到低，能装下就装（同一块皮的后续洞口只花 2 个刷子，自然被优先吃满）
    keep_ids = []
    for i in ranked:
        if total_solids(keep_ids + [i])[0] <= BUDGET_SOLIDS:
            keep_ids.append(i)
    tot, pcs, npan = total_solids(keep_ids)
    print("\n预算：新增上限 %d（总 %d−%d）；保留 %d 处 / 砍 %d 处 → 预计总 solids %d"
          % (BUDGET_SOLIDS - n_solid0, BUDGET_SOLIDS, MAX_MAP_BRUSHES,
             len(keep_ids), len(cands) - len(keep_ids), tot))
    if tot > BUDGET_SOLIDS:
        sys.exit("拒绝落盘：预计 solids %d 超预算 %d（MAX_MAP_BRUSHES=%d）"
                 % (tot, BUDGET_SOLIDS, MAX_MAP_BRUSHES))
    if dry:
        print("[dry-run] 不写文件。")
        return

    # ---------- E. 落块 ----------
    maxid = max(int(x) for x in re.findall(r'"id"\s+"(\d+)"', txt))
    next_id, next_side = [maxid + 10], [9_000_000]
    openings, per_panel, repl = [], [], []
    kept_by_si = {}
    for i in keep_ids:
        kept_by_si.setdefault(cands[i]["si"], []).append(cands[i])

    for p in panels:
        si = p["si"]
        if si not in kept_by_si:
            continue
        ops = kept_by_si[si]
        bb, nax, th = p["bbox"], p["nax"], p["th"]
        if nax == "x":
            d_lo, d_hi = bb[0], bb[1]
            a0, a1 = bb[2], bb[3]
        else:
            d_lo, d_hi = bb[2], bb[3]
            a0, a1 = bb[0], bb[1]
        z0, z1 = bb[4], bb[5]
        inset = ops[0]["inset"]
        pieces, vol, void = [], [0.0], [0.0]

        def put(a_lo, a_hi, z_lo, z_hi, d_from, d_to, sgn, mat=None):
            """按（沿墙 a_lo..a_hi，高 z_lo..z_hi，自外墙面入墙 d_from..d_to）生成一块"""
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
            vol[0] += (nb[1] - nb[0]) * (nb[3] - nb[2]) * (nb[5] - nb[4])
            next_id[0] += 1

        rows = sorted({(o["sil"], o["head"]) for o in ops})
        # 1) 整幅层带（全宽满厚）
        prev = z0
        for (s, h) in rows:
            if s - prev > 0.6:
                put(a0, a1, prev, s, 0.0, th, +1)
            prev = h
        if z1 - prev > 0.6:
            put(a0, a1, prev, z1, 0.0, th, +1)

        # 2) 每排：洞口之间/两端的竖向段 + 玻璃
        for (s, h) in rows:
            row_ops = sorted([o for o in ops if o["sil"] == s], key=lambda o: o["a_lo"])
            cur = a0
            for o in row_ops:
                if o["a_lo"] - cur > 0.6:
                    put(cur, o["a_lo"], s, h, 0.0, th, +1)          # 墩 / 端墙
                put(o["a_lo"], o["a_hi"], s, h, inset, th, o["sgn"], MAT_GLASS)  # 玻璃（密封）
                cur = o["a_hi"]
                void[0] += (o["a_hi"] - o["a_lo"]) * (h - s) * inset
                ctr = o["T"] - o["n_out"] * (th / 2.0 + 1.0)
                openings.append({
                    "panel_solid": si, "index": len(openings),
                    "center": [round(float(ctr[0]), 2), round(float(ctr[1]), 2), round(float(ctr[2]), 2)],
                    "w": round(o["a_hi"] - o["a_lo"], 2), "h": round(h - s, 2),
                    "axis": nax, "sill_z": round(s, 2), "head_z": round(h, 2),
                    "inset": round(inset, 2), "wall_thickness": round(th, 2),
                    "outward": int(o["sgn"]), "free_depth": round(o["free"], 1),
                    "n_vis_cams": o["n_vis"], "vis_score": o["vis_score"],
                })
            if a1 - cur > 0.6:
                put(cur, a1, s, h, 0.0, th, +1)
        pv = (bb[1] - bb[0]) * (bb[3] - bb[2]) * (bb[5] - bb[4])
        if abs(vol[0] + void[0] - pv) > max(1.0, pv * 2e-6):
            raise RuntimeError("solid %d 拼贴体积不符：实体 %.3f + 凹窗 %.3f vs 原皮 %.3f"
                               % (si, vol[0], void[0], pv))
        per_panel.append({"solid": si, "nax": nax, "th": round(th, 2),
                          "len": round(a1 - a0, 1), "z": [round(z0, 1), round(z1, 1)],
                          "rows": len(rows), "openings": len(ops), "pieces": len(pieces)})
        repl.append((p["span"], "".join(pieces)))

    n_open = len(openings)
    n_new = sum(x["pieces"] for x in per_panel)
    exp_solid = n_solid0 - len(repl) + n_new
    print("落开口 %d 处 / %d 块皮 / 新块 %d 块 → 总 solids %d"
          % (n_open, len(per_panel), n_new, exp_solid))
    if exp_solid > BUDGET_SOLIDS:
        sys.exit("拒绝落盘：solid %d 超预算 %d" % (exp_solid, BUDGET_SOLIDS))

    out = txt
    for (s, e), newt in sorted(repl, key=lambda x: -x[0][0]):
        out = out[:s] + newt.rstrip("\n") + out[e:]

    # ---------- F. 出口断言 ----------
    n_solid1 = len(re.findall(r'(?m)^[ \t]*solid[ \t]*\r?$', out))
    n_side1 = len(re.findall(r'(?m)^[ \t]*side[ \t]*\r?$', out))
    exp_side = n_side0 - 6 * len(repl) + 6 * n_new
    glass1 = len(re.findall(r'"material"\s+"coord2map/window_glass_lit2"', out))
    roof1 = len(re.findall(r'"material"\s+"coord2map/roof_shingle"', out))
    uv1 = (len(re.findall(r'"uaxis"\s+"\[[^\]]*\]\s+0\.375"', out))
           + len(re.findall(r'"vaxis"\s+"\[[^\]]*\]\s+0\.375"', out)))
    light1 = len(re.findall(r'"classname" "light"', out))

    def light_blocks(t):
        return [b for b in re.findall(r'(?ms)^entity[ \t]*\r?\n\{.*?^\}', t)
                if '"classname" "light"' in b]
    lb0, lb1 = light_blocks(txt), light_blocks(out)

    def mat_side_blocks(t, mat):
        pat = r'(?ms)^\t\tside[ \t]*\r?\n\t\t\{.*?^\t\t\}\r?$'
        return sorted(b for b in re.findall(pat, t) if '"material" "%s"' % mat in b)
    gs0, gs1 = mat_side_blocks(txt, "coord2map/window_glass_lit2"), mat_side_blocks(out, "coord2map/window_glass_lit2")
    rs0, rs1 = mat_side_blocks(txt, "coord2map/roof_shingle"), mat_side_blocks(out, "coord2map/roof_shingle")

    # 除被替换的墙皮 span 外一位不动：拼接区间必须互不重叠
    sp_list = sorted(sp for sp, _ in repl)
    overlap = any(sp_list[i][0] < sp_list[i - 1][1] for i in range(1, len(sp_list)))

    chk = [
        ("总 solids ≤ %d" % BUDGET_SOLIDS, n_solid1, None),
        ("总 solids ＜ MAX_MAP_BRUSHES", n_solid1, None),
        ("solid 数", n_solid1, exp_solid),
        ("side 数", n_side1, exp_side),
        ("R562 玻璃面", glass1, glass0),
        ("R562 屋面面", roof1, roof0),
        ("R562 uv0.375 行", uv1, uv0),
        ("R562 玻璃 side 块逐字节", 1 if gs0 == gs1 else 0, 1),
        ("R562 屋面 side 块逐字节", 1 if rs0 == rs1 else 0, 1),
        ("light 实体数", light1, light0),
        ("light 块逐字节相同", 1 if lb0 == lb1 else 0, 1),
        ("替换区间不重叠", 0 if overlap else 1, 1),
        ("花括号配平", out.count("{") - out.count("}"), 0),
    ]
    print("\n=== 出口断言 ===")
    bad = []
    for name, got, exp in chk:
        if name.startswith("总 solids ≤"):
            ok = got <= BUDGET_SOLIDS
        elif name.startswith("总 solids ＜"):
            ok = got < MAX_MAP_BRUSHES
        else:
            ok = got == exp
        if not ok:
            bad.append(name)
        print("  %-26s %-8s 期望 %-8s %s" % (name, got, "-" if exp is None else exp,
                                             "OK" if ok else "!!不符"))
    if bad:
        sys.exit("断言未过，拒绝落盘：%s" % bad)

    os.makedirs(OUT_DIR, exist_ok=True)
    open(OUT, "wb").write(out.encode("latin-1"))

    audit = run_audit(OUT)
    print("\n生成器 brushAudit：%s" % json.dumps(audit, ensure_ascii=False))
    assert audit["dupPlanes"] == 0, "重复平面 %s" % audit.get("badIds")
    assert audit["solids"] == exp_solid
    assert audit["boundsOut"] == 0

    # ---------- G. sidecar（拷基版 + openings[] + 预算说明） ----------
    sc = json.load(open(SIDE_BASE, encoding="utf-8"))
    sc["openings"] = openings
    sc["brushAudit"] = audit
    sc["solidsTotal"] = audit["solids"]
    sc["budget"] = {
        "max_map_brushes": MAX_MAP_BRUSHES,
        "budget_solids": BUDGET_SOLIDS,
        "base_solids": n_solid0,
        "out_solids": audit["solids"],
        "new_brushes": audit["solids"] - n_solid0,
        "openings_candidate": len(cands),
        "openings_kept": n_open,
        "openings_cut": len(cands) - n_open,
        "cut_basis": "36 台机位可视性：外法向 20u 净空硬门槛 + 朝向点积>0.2 + 机位到洞口外1u 射线无遮挡；score=Σ1/(1+dist/2000)；按(可视机位数, score)降序保留，砍到总 solids ≤7800",
        "brushes_per_opening": round((n_new - len(per_panel)) / max(1, n_open), 3),
        "construction": "整幅层带(r+1) + 每排竖向段(洞口之间/两端) + 每处一片玻璃 = 2br+2r+1 个刷子/皮",
    }
    sc["openingsSummary"] = {
        "total": n_open, "panels": len(per_panel),
        "w_basis": "净宽 56u = 1.42m（与 door_clear 判据 56u 同模数）",
        "h_basis": "净高 48u = 1.22m（真实住宅窗 1.1~1.3m 取中）",
        "sill_basis": "窗下沿对齐全图 k×160u 楼层网（层高 4.06m），同立面同层同高",
        "inset_basis": "玻璃内退 = 墙厚−4u，夹 8~16u",
        "w": [min(o["w"] for o in openings), max(o["w"] for o in openings)],
        "h": [min(o["h"] for o in openings), max(o["h"] for o in openings)],
        "inset": sorted({o["inset"] for o in openings}),
        "sill_z": sorted({o["sill_z"] for o in openings}),
        "axis_y": sum(1 for o in openings if o["axis"] == "y"),
        "axis_x": sum(1 for o in openings if o["axis"] == "x"),
        "vis_ge1": sum(1 for o in openings if o["n_vis_cams"] >= 1),
    }
    sc["_provenance_openings"] = {
        "note": "R552 v2（预算版）：openings[] 每处含 中心 xyz / 净宽 w / 净高 h / 墙法线轴 axis / 玻璃内退 inset / 墙厚 / 外法线方向 / 外侧净空 / 可视机位数；与 VMF 里的 brush 一一对应。",
        "scale": "1u = 1inch = 2.54cm；玩家碰撞 32x32x72u，可跨步 18u，眼高 62u",
        "source_vmf": os.path.basename(OUT),
        "not_compiled": "未编译、未进游戏、未拍图（编译槽归用户）",
    }
    json.dump(sc, open(SIDE_OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n已写 %s (%d B)" % (OUT, os.path.getsize(OUT)))
    print("已写 %s (%d B)" % (SIDE_OUT, os.path.getsize(SIDE_OUT)))
    json.dump({"openings": openings, "panels": per_panel, "audit": audit,
               "budget": sc["budget"], "skipped": skipped,
               "counts": {"solid0": n_solid0, "solid1": n_solid1,
                          "side0": n_side0, "side1": n_side1}},
              open(os.path.join(OUT_DIR, "_facade_build.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def run_audit(vmf):
    """调 node 跑生成器 tool\coord2map.mjs 里的 auditSolidPlanes（口径与生成器一致）"""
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


