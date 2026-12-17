# -*- coding: utf-8 -*-
r"""
R564-city 设计图纸生成脚本（可复现：同一输入 → 同一输出）
------------------------------------------------------------
产出（默认写到 repo/reports/figures/）：
  fig1_city_masterplan.png     总平面 / 街区图（city_c1/c2/c3 三幅：地标塔 / 次高塔 / 街道峡谷段 / 可进入楼 / 屋顶俯瞰点 + 360° 视线）
  fig2_city_elevation.png      立面图（地标塔 / 次高塔 / 裙楼 / 街墙楼 / 玩家比例；退台、冠部、竖肋、三段式）
  fig3_tower_section.png       竖向剖面图（大堂 → 标准办公层 → 电梯井/剪刀楼梯 → 设备层 → 天台；标高 u + 电梯停靠层）
  fig4_standard_floor.png      标准层平面图（核心筒 + 电梯厅 + 环廊 + 格子间/会议室/老板间/茶水间/机房；门位与净空）
  fig5_enterable_floor_routes.png 可进入楼每层平面与路线（1F→4F→天台：楼梯 / 电梯 / 环廊回路）
  fig6_overlook_views.png      俯瞰点平面 + 6 向视野示意（前景框 → 中景街区网格 → 远景天际线）

输入：
  --root  三图产物根目录（默认 D:\L4D2_Work\_r563_final，读 city_cN/city_cN.gen.stats.json 的 faceTags 做现状底图、
          gen/city_cN.json 的 route / roads）
  --out   图纸输出目录（默认 <repo>/reports/figures）

口径：1u = 2.54 cm（1 m = 39.37 u）；玩家身高 72u；层高模数 144u（128 + 16 楼板）。
所有设计数值集中在本文件 DESIGN 里，文档（r564_city_design.md）引用同一套数。
"""
import argparse, json, math, os, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, Wedge, FancyArrowPatch, Arc, FancyBboxPatch
from matplotlib.lines import Line2D

# ---- 中文字体（Windows 自带）----
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

U_M = 0.0254          # 1u = 2.54cm
PLAYER_H = 72.0       # 玩家身高 u
STORY_H = 144.0       # 层高模数 128 + 16

# =====================================================================
# 设计数值（与 r564_city_design.md 一一对应）
# =====================================================================
DESIGN = dict(
    # 地标塔总高（u）：三图各一档，均落在 30–50 倍玩家高（2160–3600u）内
    landmark=dict(city_c1=3000, city_c2=2800, city_c3=3300),
    # 次高塔 = 地标 × 比例（60–80%）：T1=可进入楼（观景塔，电梯所在）
    secondary_ratio=[0.74, 0.68, 0.62],
    # 街道峡谷：两侧街墙 ≥1800u、沿街长度 ≥2400u、街宽 ≤900u（H/W = 2.0）
    canyon=dict(wall_h=1800, wall_len=2400, street_w=900),
    # 三段式标高（任意楼通用）
    seg=dict(podium_top=220,    # 底商门头段 0–220u（招牌 132–156，雨棚 220）
             window_bay=96,     # 中段窗格开间 96u、窗 48×72u（小而密）
             ),
    # 可进入楼 A1（= T1 观景塔，city_c1 口径 H=2220u）
    tower=dict(H=2220, fp=1600,
               z_lobby_top=288,   # 1F 大堂：挑高 2 层（0–288u）
               z_offA_top=432,    # 2F 标准办公层 A：288–432u
               z_offB_top=576,    # 3F 标准办公层 B：432–576u
               z_mech_top=720,    # 4F 设备/避难层：576–720u
               z_roof=2220),      # 天台观景层屋面 2220u（上方女儿墙/设备/天线）
    # 电梯：func_elevator 轿厢外框 128×128，井道内净 96×96，门洞 64×100
    elev=dict(car=128, inner=96, door_w=64, door_h=100, speed=600,
              stops=[("stop_1", 16, "1F 大堂"), ("stop_2", 432, "3F 办公层B"), ("stop_3", 2220, "天台·观景层")]),
)

# 平面图核心筒布置（相对楼层中心，u）：x 向右为东，y 向上为北
CORE = dict(size=720,
            # (name, x0, y0, x1, y1, kind) —— 核心筒 720×720u（18.3m），占标准层 1600² 的 20%
            cells=[
                ("客梯1", -340, -340, -190, -150, "elev"),
                ("客梯2", -170, -340, -20, -150, "elev"),
                ("消防电梯", 0, -340, 150, -150, "fire"),
                ("消防前室", 170, -340, 350, -90, "lobby"),
                ("剪刀楼梯A", -340, 20, -200, 320, "stair"),
                ("剪刀楼梯B", -180, 20, -40, 320, "stair"),
                ("男卫", -20, 80, 140, 320, "wc"),
                ("女卫", 160, 80, 340, 320, "wc"),
                ("强电", 60, -130, 130, -40, "shaft"),
                ("弱电", 135, -130, 205, -40, "shaft"),
                ("给排水", 210, -130, 280, -40, "shaft"),
                ("风井", 285, -130, 350, -40, "shaft"),
            ])
# 标准层：楼板 1600×1600；核心筒半宽 360 → 环廊 128 → 外围办公进深 312（1600 = 720 + 2×128 + 2×312）
RING = dict(corridor=128, outer=800, core_half=360)


# =====================================================================
# 读现状底图
# =====================================================================
def load_map(root, nm):
    """读某图：现有楼 footprint（faceTags trim bbox）+ route + roads"""
    d = json.load(open(os.path.join(root, nm, nm + ".gen.stats.json"), encoding="utf-8-sig"))
    by = {}
    for x in d.get("faceTags", []):
        by.setdefault(x.get("building"), {})[x.get("kind")] = x.get("box")
    blds = []
    for b, kk in by.items():
        tr, pl = kk.get("trim"), kk.get("plinth")
        if not tr or not pl:
            continue
        # box = [x0, y0, z0, x1, y1, z1]
        blds.append(dict(b=b, x0=tr[0], y0=tr[1], x1=tr[3], y1=tr[4], zbase=pl[2], ztop=tr[5]))
    scene = json.load(open(os.path.join(root, nm, "gen", nm + ".json"), encoding="utf-8-sig"))
    return blds, scene.get("route") or [], scene.get("roads") or []


def free_spot(blds, anchor, size, ring=(0, 600, 900, 1200, 1500, 1800), margin=120):
    """在 anchor 周围找一个不与现状楼位重叠的 size×size 落位（8 方位 × 多个半径）。"""
    ax, ay = anchor
    h = size / 2.0
    for r in ring:
        for k in range(8 if r else 1):
            ang = k * math.pi / 4
            cx, cy = ax + r * math.cos(ang), ay + r * math.sin(ang)
            if all(b["x1"] < cx - h - margin or b["x0"] > cx + h + margin or
                   b["y1"] < cy - h - margin or b["y0"] > cy + h + margin for b in blds):
                return cx, cy
    return ax, ay


def seg_pt(route, i, t):
    """route 第 i 段上比例 t 处的点 + 单位方向 + 单位法向（左法向）"""
    (ax, ay), (bx, by) = route[i], route[i + 1]
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    return (ax + dx * t, ay + dy * t), (ux, uy), (-uy, ux), L


# =====================================================================
# 图 1 · 总平面 / 街区图
# =====================================================================
def _dist_pt_seg(px, py, a, b):
    """点到线段距离（放置避让用）"""
    ax_, ay_ = a; bx_, by_ = b
    dx, dy = bx_ - ax_, by_ - ay_
    L2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / L2))
    return math.hypot(px - (ax_ + t * dx), py - (ay_ + t * dy))


def _rect_ok(bs, placed, route, x, y, half, margin=150, route_clear=280):
    """候选落位：不出图幅、不压现状楼、不压已放设计块、不压路线走廊"""
    if abs(x) > 4550 or abs(y) > 4550:
        return False
    for b in bs:
        if not (b["x1"] < x - half - margin or b["x0"] > x + half + margin or
                b["y1"] < y - half - margin or b["y0"] > y + half + margin):
            return False
    for (qx, qy, qh) in placed:
        if abs(qx - x) < qh + half + 130 and abs(qy - y) < qh + half + 130:
            return False
    for i in range(len(route) - 1):
        if _dist_pt_seg(x, y, route[i], route[i + 1]) < half + route_clear:
            return False
    return True


def _find_spot(bs, placed, route, anchors, size, radii=(0, 300, 600, 900, 1200, 1500, 1800, 2200, 2600, 3000), n=24):
    """从若干 anchor 依次尝试，在半径环上找第一个合法落位"""
    half = size / 2.0
    for anchor in anchors:
        for r in radii:
            for k in range(n if r > 0 else 1):
                ang = 2 * math.pi * k / n
                x = anchor[0] + r * math.cos(ang); y = anchor[1] + r * math.sin(ang)
                if _rect_ok(bs, placed, route, x, y, half):
                    return x, y
    return anchors[0]


def fig1(root, outdir):
    fig, axes = plt.subplots(1, 3, figsize=(24, 8.8))
    titles = {
        "city_c1": "city_c1（seed 2001）· 帝国式退台塔 + 尖顶",
        "city_c2": "city_c2（seed 2002）· 棱柱收分塔 + 桅杆",
        "city_c3": "city_c3（seed 2003）· 竹节退台塔 + 塔冠环",
    }
    # 三图峡谷段分配：c1=S2 中段、c2=S1 中段、c3=S3 中段
    canyon_seg = {"city_c1": 1, "city_c2": 0, "city_c3": 2}

    for ax, nm in zip(axes, ("city_c1", "city_c2", "city_c3")):
        blds, route, roads = load_map(root, nm)
        placed = []
        # ---- 现状底图：道路（浅灰）----
        for r in roads:
            (x0, y0), (x1, y1) = r[0], r[1]
            ax.plot([x0, x1], [y0, y1], color="#c9c9c9", lw=7, solid_capstyle="butt", zorder=1)
        # ---- 现状楼 footprint ----
        for b in blds:
            ax.add_patch(Rectangle((b["x0"], b["y0"]), b["x1"] - b["x0"], b["y1"] - b["y0"],
                                   facecolor="#e6e6e6", edgecolor="#8a8a8a", lw=0.7, zorder=2))
        ax.text(0, -5340, "现状 %d 栋楼（灰）：外高 348/474/600u（体高 252/378/504u）· 3 档" % len(blds),
                ha="center", va="bottom", fontsize=8.5, color="#666666")

        # ---- 路线 ----
        rx = [p[0] for p in route]; ry = [p[1] for p in route]
        ax.plot(rx, ry, color="#111111", lw=2.2, ls=(0, (9, 5)), zorder=6)
        for i, (px, py) in enumerate(route):
            ax.plot(px, py, "o", ms=6, mfc="white", mec="#111111", mew=1.5, zorder=7)
            ax.annotate("P%d" % i, (px, py), xytext=(7, 6), textcoords="offset points", fontsize=9, fontweight="bold", zorder=8)
        for i in range(3):
            p, uv, nv, L = seg_pt(route, i, 0.5)
            ax.text(p[0] - nv[0] * 265, p[1] - nv[1] * 265, "S%d %.0fu" % (i + 1, L),
                    ha="center", va="center", fontsize=7.8, color="#333333",
                    bbox=dict(fc="white", ec="none", alpha=0.78, pad=0.6), zorder=7)

        # ---- 街道峡谷段 ----
        ci = canyon_seg[nm]
        cw = DESIGN["canyon"]
        Lseg = seg_pt(route, ci, 0)[3]
        t0 = max(0.06, 0.5 - (cw["wall_len"] / 2) / Lseg)
        t1 = min(0.94, 0.5 + (cw["wall_len"] / 2) / Lseg)
        pa, _, nva, _ = seg_pt(route, ci, t0)
        pb, _, nvb, _ = seg_pt(route, ci, t1)
        for (p, nv) in ((pa, nva), (pb, nvb)):     # 街宽界：两侧 450u
            for sg in (+1, -1):
                q = (p[0] + sg * nv[0] * cw["street_w"] / 2, p[1] + sg * nv[1] * cw["street_w"] / 2)
                ax.plot([p[0], q[0]], [p[1], q[1]], color="#d62728", lw=1.6, ls=":", zorder=5)
        for sg in (+1, -1):                        # 两侧街墙带
            off = sg * cw["street_w"] / 2
            ax.plot([pa[0] + nva[0] * off, pb[0] + nvb[0] * off],
                    [pa[1] + nva[1] * off, pb[1] + nvb[1] * off],
                    color="#d62728", lw=6, alpha=0.32, solid_capstyle="butt", zorder=4)
        pm, uvm, nvm, _ = seg_pt(route, ci, 0.5)
        side = 1 if nm != "city_c3" else -1
        ax.annotate("街道峡谷段 S%d\n两侧街墙 ≥%du×%du\n街宽 ≤%du · H/W ≥ 2.0"
                    % (ci + 1, cw["wall_h"], cw["wall_len"], cw["street_w"]),
                    xy=(pm[0] + side * nvm[0] * 330, pm[1] + side * nvm[1] * 330),
                    xytext=(pm[0] + side * nvm[0] * 1500, pm[1] + side * nvm[1] * 1500),
                    fontsize=8.5, color="#b22222", ha="center", va="center",
                    bbox=dict(fc="#fff3f3", ec="#d62728", lw=0.9, pad=2.5),
                    arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.0), zorder=11)

        # ---- 仰视点（楼脚 45–60°）----
        pf, _, _, _ = seg_pt(route, ci, t0 + 0.10 * (t1 - t0))
        ax.plot(pf[0], pf[1], marker="^", ms=10, color="#ff7f0e", zorder=9)
        ax.annotate("仰视点 45–60°", xy=(pf[0], pf[1]), xytext=(pf[0] + 320, pf[1] - 520),
                    fontsize=8, color="#c75a00", ha="center",
                    arrowprops=dict(arrowstyle="-", color="#c75a00", lw=0.8), zorder=9)

        # ---- 地标塔 L：峡谷尽头（转角）之后 → “转角后释放巨构” ----
        LH = DESIGN["landmark"][nm]
        pe, uve, nve, _ = seg_pt(route, ci, t1)
        anchor_L = [(pe[0] + uve[0] * 1000 + sg * nve[0] * 600, pe[1] + uve[1] * 1000 + sg * nve[1] * 600)
                    for sg in (1, -1)]
        anchor_L.append((pe[0] + uve[0] * 1500, pe[1] + uve[1] * 1500))
        lx, ly = _find_spot(blds, placed, route, anchor_L, 1500)
        placed.append((lx, ly, 750))
        ax.add_patch(Rectangle((lx - 750, ly - 750), 1500, 1500, facecolor="#ffe08a", edgecolor="#b8860b",
                               lw=1.8, zorder=6))
        ax.plot(lx, ly, marker="*", ms=17, color="#b8860b", zorder=7)
        ax.annotate("地标塔 L · H=%du\n(%.0f m，%.1f×玩家高)" % (LH, LH * U_M, LH / PLAYER_H),
                    xy=(lx + 500, ly + 750), xytext=(lx, ly + 1250 if ly < 3400 else ly - 1500),
                    fontsize=8.6, fontweight="bold", color="#7a5a00", ha="center",
                    bbox=dict(fc="#fffbe8", ec="#b8860b", lw=0.9, pad=2.2),
                    arrowprops=dict(arrowstyle="->", color="#b8860b", lw=0.9), zorder=12)

        # ---- 次高塔 ×3（T1 = 可进入楼·电梯塔）----
        SH = [round(LH * r) for r in DESIGN["secondary_ratio"]]
        p1, uv1, nv1, _ = seg_pt(route, 0, 0.42)
        t1x, t1y = _find_spot(blds, placed, route,
                              [(p1[0] + nv1[0] * 1500, p1[1] + nv1[1] * 1500),
                               (p1[0] - nv1[0] * 1500, p1[1] - nv1[1] * 1500)], 1600)
        placed.append((t1x, t1y, 800))
        t2x, t2y = _find_spot(blds, placed, route, [(lx + 1850, ly - 350), (lx - 1850, ly + 350),
                                                    (lx, ly + 1900), (lx, ly - 1900)], 1100)
        placed.append((t2x, t2y, 550))
        p3, uv3, nv3, _ = seg_pt(route, 2, 0.68)
        t3x, t3y = _find_spot(blds, placed, route,
                              [(p3[0] + nv3[0] * 1500, p3[1] + nv3[1] * 1500),
                               (p3[0] - nv3[0] * 1500, p3[1] - nv3[1] * 1500)], 1100)
        placed.append((t3x, t3y, 550))

        for (tx, ty, sz, hh, tag, isT1) in ((t1x, t1y, 1600, SH[0], "T1 可进入楼·电梯塔", True),
                                            (t2x, t2y, 1100, SH[1], "T2 次高塔", False),
                                            (t3x, t3y, 1100, SH[2], "T3 次高塔", False)):
            ax.add_patch(Rectangle((tx - sz / 2, ty - sz / 2), sz, sz,
                                   facecolor="#bfe3ff" if isT1 else "#dff0ff",
                                   edgecolor="#1f6fb2", lw=2.0 if isT1 else 1.2, zorder=6))
            if isT1:
                ax.plot(tx, ty, marker="s", ms=10, color="#1f6fb2", zorder=7)
            # 标签放块下方；若已贴近图幅底边则改放上方
            up = (ty - sz / 2 - 430) < -4450
            ax.annotate("%s\nH=%du" % (tag, hh), xy=(tx, ty + sz / 2 if up else ty - sz / 2),
                        xytext=(tx, ty + sz / 2 + 430 if up else ty - sz / 2 - 430),
                        fontsize=8.2, color="#134a78", ha="center",
                        bbox=dict(fc="#f2f9ff", ec="#1f6fb2", lw=0.8, pad=1.8),
                        arrowprops=dict(arrowstyle="-", color="#1f6fb2", lw=0.8), zorder=12)

        # ---- 屋顶俯瞰点 + 360° 视线覆盖 ----
        RVI = 2700
        ax.add_patch(Circle((t1x, t1y), RVI, fill=False, ls="--", lw=1.6, ec="#0a8f4d", zorder=5))
        for k in range(8):
            ang = math.radians(90 - k * 45)
            ax.plot([t1x, t1x + RVI * math.cos(ang)], [t1y, t1y + RVI * math.sin(ang)],
                    color="#0a8f4d", lw=0.8, alpha=0.7, ls=":", zorder=5)
        ax.annotate("屋顶俯瞰点（T1 天台 z=%du）\n360° 视野：≥2 个街区网格 + 地标塔 + 天际线轮廓"
                    % DESIGN["tower"]["z_roof"], xy=(t1x, t1y + 640), xytext=(-1900, 4350),
                    fontsize=8.2, color="#075f33", ha="center", va="center",
                    bbox=dict(fc="#eefaf3", ec="#0a8f4d", lw=0.9, pad=2.4),
                    arrowprops=dict(arrowstyle="->", color="#0a8f4d", lw=1.1), zorder=13)

        # ---- 图框 / 网格坐标 / 比例尺 / 指北 ----
        ax.set_xlim(-5400, 5400); ax.set_ylim(-5400, 5400)
        ax.set_aspect("equal")
        for gx in range(-4000, 4001, 2000):
            ax.axvline(gx, color="#dcdcdc", lw=0.5, zorder=0)
            ax.text(gx, -5550, str(gx), fontsize=6.5, ha="center", color="#888")
        for gy in range(-4000, 4001, 2000):
            ax.axhline(gy, color="#dcdcdc", lw=0.5, zorder=0)
            ax.text(-5550, gy, str(gy), fontsize=6.5, ha="right", va="center", color="#888")
        ax.set_title(titles[nm], fontsize=13, pad=10)
        ax.set_xlabel("X (u)（图幅 ±4948u = ±125.7m）", fontsize=8.5)
        if nm == "city_c1":
            ax.set_ylabel("Y (u)", fontsize=8.5)
        # 比例尺 1000u
        ax.add_patch(Rectangle((-4950, 4750), 1000, 80, facecolor="#222", edgecolor="none", zorder=9))
        ax.add_patch(Rectangle((-3950, 4750), 1000, 80, facecolor="white", edgecolor="#222", lw=0.8, zorder=9))
        ax.text(-4450, 4970, "500u", fontsize=6.8, ha="center")
        ax.text(-3450, 4970, "1000u (25.4m)", fontsize=6.8, ha="center")
        ax.annotate("N", xy=(-5000, 4200), xytext=(-5000, 3600), fontsize=11, fontweight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-|>", color="black", lw=1.6), zorder=10)
        ax.set_xticks([]); ax.set_yticks([])

    # ---- 图例 ----
    hand = [
        Line2D([0], [0], color="#111111", lw=2.2, ls=(0, (9, 5)), label="路线（现状 route，S1 4213u + S2 4658u + S3 4280u = 13151u）"),
        Line2D([0], [0], color="#d62728", lw=6, alpha=0.4, label="街道峡谷段（两侧街墙 ≥1800u / 街宽 ≤900u）"),
        Rectangle((0, 0), 1, 1, fc="#e6e6e6", ec="#8a8a8a", label="现状楼 footprint（36 栋，最高 600u）"),
        Rectangle((0, 0), 1, 1, fc="#ffe08a", ec="#b8860b", label="地标塔 L（2200–3600u，30–50×玩家高）"),
        Rectangle((0, 0), 1, 1, fc="#bfe3ff", ec="#1f6fb2", label="次高塔（60–80% 地标高）；T1 = 可进入楼（电梯）"),
        Line2D([0], [0], color="#0a8f4d", lw=1.6, ls="--", label="屋顶俯瞰点 360° 视线范围（半径 2700u ≈ 68.6m）"),
        Line2D([0], [0], marker="^", color="#ff7f0e", lw=0, ms=9, label="楼脚仰视点（相机上仰 45–60°）"),
    ]
    fig.legend(handles=hand, loc="lower center", ncol=4, fontsize=9, frameon=True, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle("图 1  R564-city 总平面 / 街区设计布置图（底图 = R563 现状三图；设计叠层 = 第 2 步生成器落地目标）",
                 fontsize=15, y=0.985)
    fig.tight_layout(rect=(0, 0.05, 1, 0.955))
    p = os.path.join(outdir, "fig1_city_masterplan.png")
    fig.savefig(p, dpi=130); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 2 · 立面图
# =====================================================================
def fig2(outdir):
    fig, ax = plt.subplots(figsize=(17, 12))
    x = 0
    # 五类立面：街墙楼（峡谷）/ 裙楼 / 次高塔 T1 / 地标塔 / 玩家
    def setback_box(x0, w0, z0, z1, w, col, ec, hatch=None, lw=1.4):
        ax.add_patch(Rectangle((x0 - w / 2, z0), w, z1 - z0, facecolor=col, edgecolor=ec, lw=lw,
                               hatch=hatch, zorder=3))

    def window_grid(x0, w, z0, z1, bay=96, win_w=48, win_h=72, story=144, col="#5a8fb3"):
        """中段重复窗格：小而密（开间 96u、窗 48×72u、每层 144u）"""
        nx = int(w // bay)
        if nx < 1: return
        off = (w - nx * bay) / 2
        for i in range(nx):
            cx = x0 - w / 2 + off + i * bay + bay / 2
            z = z0 + 24
            while z + win_h < z1 - 16:
                ax.add_patch(Rectangle((cx - win_w / 2, z), win_w, win_h, facecolor=col, edgecolor="none",
                                       alpha=0.85, zorder=4))
                z += story

    def pilasters(x0, w, z0, z1, n=7, col="#c8b25a"):
        for i in range(n + 1):
            px = x0 - w / 2 + w * i / n
            ax.plot([px, px], [z0, z1], color=col, lw=2.0, alpha=0.9, zorder=5)

    # ---- (a) 街墙楼 1800u：峡谷两侧直筒 ----
    x = -800
    w = 240
    ax.add_patch(Rectangle((x - w / 2, 0), w, 1800, facecolor="#dfe9f2", edgecolor="#3a4a5a", lw=1.5, zorder=3))
    window_grid(x, w, 220, 1800, bay=96)
    pilasters(x, w, 220, 1800, n=4)
    ax.add_patch(Rectangle((x - w / 2, 0), w, 220, facecolor="#8a6f4e", edgecolor="#3a4a5a", lw=1.2, zorder=5))
    ax.add_patch(Rectangle((x - w / 2, 1800), w, 40, facecolor="#b9b9b9", edgecolor="black", lw=0.8, zorder=5))
    ax.text(x, -160, "街墙楼\n1800u", ha="center", va="top", fontsize=9)
    ax.annotate("", xy=(x + w / 2 + 40, 0), xytext=(x + w / 2 + 40, 1800),
                arrowprops=dict(arrowstyle="<->", color="#3a4a5a", lw=1.2))
    ax.text(x + w / 2 + 60, 900, "1800u\n(45.7m)", fontsize=8.5, va="center")

    # ---- (b) 裙楼 400–900u（取 600）----
    x = -400
    w = 360
    ax.add_patch(Rectangle((x - w / 2, 0), w, 600, facecolor="#f3e2c7", edgecolor="#7a5b2b", lw=1.5, zorder=3))
    ax.add_patch(Rectangle((x - w / 2, 0), w, 220, facecolor="#a9855a", edgecolor="#7a5b2b", lw=1.2, zorder=5))
    window_grid(x, w, 220, 560, bay=96, win_w=56, win_h=80)
    ax.add_patch(Rectangle((x - w / 2, 600), w, 48, facecolor="#c9c9c9", edgecolor="black", lw=0.8, zorder=5))
    ax.text(x, -160, "裙楼\n400–900u（图示 600）", ha="center", va="top", fontsize=9)
    ax.annotate("", xy=(x + w / 2 + 40, 0), xytext=(x + w / 2 + 40, 600),
                arrowprops=dict(arrowstyle="<->", color="#7a5b2b", lw=1.2))
    ax.text(x + w / 2 + 60, 300, "600u\n(15.2m)", fontsize=8.5, va="center")

    # ---- (c) 次高塔 T1 = 可进入楼 2220u（60–80%）----
    x = 120
    H1 = DESIGN["tower"]["H"]   # 2220
    w0 = 300
    ax.add_patch(Rectangle((x - w0 / 2, 0), w0, 1440, facecolor="#dff0ff", edgecolor="#1f6fb2", lw=1.6, zorder=3))
    window_grid(x, w0, 220, 1440, bay=96)
    pilasters(x, w0, 220, 1440, n=6)
    ax.add_patch(Rectangle((x - w0 * 0.40, 1440), w0 * 0.80, 420, facecolor="#cfe8ff", edgecolor="#1f6fb2", lw=1.6, zorder=3))
    window_grid(x, w0 * 0.80, 1440, 1860, bay=96)
    ax.add_patch(Rectangle((x - w0 * 0.30, 1860), w0 * 0.60, 200, facecolor="#9fd0f5", edgecolor="#1f6fb2", lw=1.4, zorder=3))
    # 冠部：设备层百叶 + 尖顶
    ax.add_patch(Rectangle((x - w0 * 0.26, 2060), w0 * 0.52, 110, facecolor="#7f9bb0", edgecolor="#1f6fb2", lw=1.4, zorder=5, hatch="///"))
    ax.add_patch(Polygon([[x - 26, 2170], [x + 26, 2170], [x, H1]], closed=True, facecolor="#2c4a63", edgecolor="#1f6fb2", lw=1.2, zorder=5))
    ax.add_patch(Rectangle((x - w0 / 2, 0), w0, 220, facecolor="#8a6f4e", edgecolor="#1f6fb2", lw=1.2, zorder=5))
    ax.text(x, -160, "次高塔 T1（可进入楼·电梯塔）\nH = %du" % H1, ha="center", va="top", fontsize=9, color="#134a78")
    ax.annotate("", xy=(x + w0 / 2 + 40, 0), xytext=(x + w0 / 2 + 40, H1),
                arrowprops=dict(arrowstyle="<->", color="#1f6fb2", lw=1.2))
    ax.text(x + w0 / 2 + 60, H1 / 2, "%du\n(%.1f m)" % (H1, H1 * U_M), fontsize=8.5, va="center")

    # ---- (d) 地标塔 L 3000u（c1 口径）----
    x = 760
    LH = DESIGN["landmark"]["city_c1"]   # 3000
    # 三段退台
    segs = [(0, 1400, 380), (1400, 2300, 380 * 0.82), (2300, 2660, 380 * 0.58)]
    for z0, z1, ww in segs:
        ax.add_patch(Rectangle((x - ww / 2, z0), ww, z1 - z0, facecolor="#ffe8a8", edgecolor="#b8860b", lw=1.6, zorder=3))
        window_grid(x, ww, max(z0, 220), z1, bay=96)
        pilasters(x, ww, max(z0, 220), z1, n=max(4, int(ww // 36)))
        # 退台栏板
        ax.add_patch(Rectangle((x - ww / 2, z1), ww, 26, facecolor="#d9b64a", edgecolor="#b8860b", lw=1.0, zorder=5))
    ax.add_patch(Rectangle((x - 190, 0), 380, 220, facecolor="#8a6f4e", edgecolor="#b8860b", lw=1.2, zorder=6))
    # 冠部：设备层 + 尖顶 + 天线
    ax.add_patch(Rectangle((x - 90, 2660), 180, 110, facecolor="#bfa14a", edgecolor="#b8860b", lw=1.4, zorder=5, hatch="///"))
    ax.add_patch(Polygon([[x - 46, 2770], [x + 46, 2770], [x, 2930]], closed=True, facecolor="#7a5a00", edgecolor="#b8860b", lw=1.2, zorder=5))
    ax.plot([x, x], [2930, LH], color="#7a5a00", lw=2.4, zorder=5)
    ax.text(x, -160, "地标塔 L\nH = %du" % LH, ha="center", va="top", fontsize=9, color="#7a5a00")
    ax.annotate("", xy=(x + 210, 0), xytext=(x + 210, LH),
                arrowprops=dict(arrowstyle="<->", color="#b8860b", lw=1.2))
    ax.text(x + 230, LH + 60, "%du\n(%.1f m)\n%.1f×玩家高" % (LH, LH * U_M, LH / PLAYER_H), fontsize=8.5, va="bottom")
    # 退台标注
    for zz, ww, lab in ((1400, 380, "退台① 内收 18%"), (2300, 380 * 0.82, "退台② 内收 29%"), (2660, 380 * 0.58, "冠部 设备层+尖顶+天线")):
        ax.annotate(lab, xy=(x + ww / 2, zz), xytext=(x + 330, zz + 60), fontsize=7.6, color="#7a5a00",
                    arrowprops=dict(arrowstyle="->", color="#b8860b", lw=0.8))
    # 三段式标注（地标塔左侧）
    for z0, z1, lab in ((0, 220, "①底商门头 0–220u"), (220, 2660, "②中段窗格（窗 48×72，开间 96，层高 144）"), (2660, LH, "③顶冠 2660–3000u")):
        ax.annotate(lab, xy=(x - 190, (z0 + z1) / 2), xytext=(x - 620, (z0 + z1) / 2 + 40),
                    fontsize=8.0, color="#5a4300", ha="right",
                    bbox=dict(fc="#fffbe8", ec="#b8860b", lw=0.6, pad=1.5),
                    arrowprops=dict(arrowstyle="->", color="#b8860b", lw=0.8))

    # ---- (e) 玩家 72u 比例尺人 ----
    x = 1120
    ax.add_patch(Rectangle((x - 10, 0), 20, 52, facecolor="#333", edgecolor="none", zorder=6))
    ax.add_patch(Circle((x, 60), 12, facecolor="#333", edgecolor="none", zorder=6))
    ax.text(x, -60, "玩家\n72u\n(1.83m)", ha="center", va="top", fontsize=8.5, fontweight="bold")
    ax.annotate("", xy=(x + 40, 0), xytext=(x + 40, 72), arrowprops=dict(arrowstyle="<->", color="#333", lw=1.0))
    ax.text(x + 55, 36, "72u", fontsize=8, va="center")

    # ---- 高度档位横线 ----
    for zz, lab in ((220, "220 底商顶"), (600, "600"), (900, "900 裙楼上限"), (1800, "1800 峡谷街墙下限"), (2220, "2220 T1"), (3000, "3000 地标")):
        ax.axhline(zz, color="#999", lw=0.5, ls=":")
        ax.text(-960, zz, lab, fontsize=7, va="center", ha="right", color="#666")

    ax.set_xlim(-1100, 1250); ax.set_ylim(-260, 3450)
    ax.set_xlabel("（立面展开示意，单位 u；1u=2.54cm，水平轴非统一比例）", fontsize=9)
    ax.set_ylabel("标高 z（u）", fontsize=11)
    ax.set_title("图 2  city 立面图：地标塔 / 次高塔 / 裙楼 / 街墙楼 的体量层级、退台节奏、冠部与三段式竖线", fontsize=14, pad=12)
    ax.grid(axis="y", color="#e8e8e8", lw=0.5)
    ax.set_axisbelow(True)
    fig.tight_layout()
    p = os.path.join(outdir, "fig2_city_elevation.png")
    fig.savefig(p, dpi=130); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 3 · 竖向剖面图（可进入楼 T1）
# =====================================================================
def fig3(outdir):
    T = DESIGN["tower"]
    H = T["H"]; FP = T["fp"]
    fig, ax = plt.subplots(figsize=(14, 17))
    # 外轮廓
    ax.add_patch(Rectangle((-FP / 2, 0), FP, H, facecolor="#f7f9fc", edgecolor="#1f6fb2", lw=2.0, zorder=1))
    # 楼层填充
    layers = [
        (0, 16, "#bbbbbb", "结构楼板 16u"),
        (16, T["z_lobby_top"], "#f3e2c7", "1F 大堂（挑高 2 层 = 272u 净高）"),
        (T["z_lobby_top"], T["z_offA_top"], "#dff0ff", "2F 标准办公层 A"),
        (T["z_offA_top"], T["z_offB_top"], "#dff0ff", "3F 标准办公层 B"),
        (T["z_offB_top"], T["z_mech_top"], "#e2e2e2", "4F 设备 / 避难层"),
    ]
    for z0, z1, col, lab in layers:
        ax.add_patch(Rectangle((-FP / 2, z0), FP, z1 - z0, facecolor=col, edgecolor="#556", lw=0.8, zorder=2))
    ax.add_patch(Rectangle((-FP / 2, T["z_mech_top"]), FP, H - T["z_mech_top"], facecolor="#eef3f8",
                           edgecolor="#556", lw=0.8, hatch="...", zorder=2))
    ax.text(360, (T["z_mech_top"] + H) / 2, "5F–15F 上部塔身\n（外观层：窗格 + 竖肋，不开放）\n标高 %d – %d u" % (T["z_mech_top"], H),
            ha="center", va="center", fontsize=10.5, color="#555",
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=3), zorder=8)

    # ---- 电梯井（中央偏左）----
    ex = -180
    ax.add_patch(Rectangle((ex - 64, 0), 128, H - 16, facecolor="#d9ecff", edgecolor="#1f6fb2", lw=1.2, ls="--", zorder=3))
    for name, z, lab in DESIGN["elev"]["stops"]:
        ax.add_patch(Rectangle((ex - 64, z - 16), 128, 16, facecolor="#1f6fb2", edgecolor="none", zorder=5))
        ax.plot([ex - 90, ex + 90], [z, z], color="#1f6fb2", lw=2.0, zorder=6)
        ax.text(ex - 76, z + 10, "停靠 %s  %s  z=%du" % (name, lab, z),
                fontsize=8.6, color="#134a78", ha="right", va="bottom", fontweight="bold",
                bbox=dict(fc="white", ec="none", alpha=0.88, pad=1.5), zorder=8)
        # 厅门
        ax.plot([ex - 64, ex - 64], [z, z + 100], color="#134a78", lw=3.4, zorder=7)
    # 轿厢（画在天台层）
    ax.add_patch(Rectangle((ex - 56, H - 16 - 104), 112, 104, facecolor="#9fd0f5", edgecolor="#134a78", lw=1.5, zorder=6))
    ax.text(ex, H - 16 - 52, "轿厢\nfunc_elevator\n128×128 平台", ha="center", va="center", fontsize=7.5, color="#134a78")
    ax.annotate("电梯井（竖井）\nfunc_elevator speed=600\n上/下：top/bottom 坐标\n停靠：MoveToFloor 参数=层名",
                xy=(ex + 64, 1100), xytext=(ex + 250, 1150), fontsize=9, color="#134a78",
                bbox=dict(fc="#eaf4ff", ec="#1f6fb2", lw=0.8, pad=2),
                arrowprops=dict(arrowstyle="->", color="#1f6fb2", lw=1.0), zorder=9)

    # ---- 剪刀楼梯（中央偏右）----
    sx = 200
    ax.add_patch(Rectangle((sx - 96, 0), 192, T["z_mech_top"], facecolor="#e8f5e9", edgecolor="#2e7d32", lw=1.2, zorder=3))
    zz = 16
    k = 0
    while zz < T["z_mech_top"] - 20:
        zz2 = min(zz + 72, T["z_mech_top"])
        x0 = sx - 70 if k % 2 == 0 else sx + 10
        ax.add_patch(Polygon([[x0, zz], [x0 + 60, zz], [x0 + 60, zz2], [x0, zz2]], closed=True,
                             facecolor="#a5d6a7" if k % 2 == 0 else "#81c784", edgecolor="#2e7d32", lw=0.6, zorder=4))
        zz = zz2; k += 1
    ax.annotate("剪刀楼梯（疏散）\n两跑错位：A 跑 1F-3F\nB 跑 2F-4F，中间设前室\n净宽 128u，踏步 16×32",
                xy=(sx + 96, 400), xytext=(sx + 200, 420), fontsize=9, color="#1b5e20",
                bbox=dict(fc="#eef8ee", ec="#2e7d32", lw=0.8, pad=2),
                arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1.0), zorder=9)

    # ---- 天台 ----
    zr = H
    ax.add_patch(Rectangle((-FP / 2, zr), 24, 48, facecolor="#777", edgecolor="black", zorder=6))
    ax.add_patch(Rectangle((FP / 2 - 24, zr), 24, 48, facecolor="#777", edgecolor="black", zorder=6))
    ax.text(-FP / 2 + 16, zr + 74, "女儿墙 48u（≈1.22m）", fontsize=7.5, color="#333")
    ax.add_patch(Rectangle((-420, zr), 220, 130, facecolor="#cfd8dc", edgecolor="#333", lw=1.2, zorder=5))
    ax.text(-310, zr + 60, "电梯机房\n+ 水箱", ha="center", va="center", fontsize=8)
    ax.add_patch(Rectangle((180, zr), 260, 110, facecolor="#b0bec5", edgecolor="#333", lw=1.2, zorder=5))
    ax.text(310, zr + 50, "冷却塔\n+ 空调外机", ha="center", va="center", fontsize=8)
    ax.plot([520, 520], [zr, zr + 380], color="#333", lw=2.5, zorder=5)
    ax.plot([520, 490], [zr + 300, zr + 300], color="#333", lw=2.0, zorder=5)
    ax.plot([520, 550], [zr + 260, zr + 260], color="#333", lw=2.0, zorder=5)
    ax.text(560, zr + 250, "天线 / 避雷针\n（+380u）", fontsize=8.5, va="center")
    ax.annotate("天台观景层 z=%du\n（屋顶俯瞰点：360° 视线）" % zr, xy=(0, zr), xytext=(0, zr + 620),
                fontsize=11, ha="center", color="#0a5d38", fontweight="bold",
                bbox=dict(fc="#eefaf3", ec="#0a8f4d", lw=1.0, pad=3),
                arrowprops=dict(arrowstyle="->", color="#0a8f4d", lw=1.2), zorder=10)

    # ---- 左侧标高尺 ----
    for zz in (0, 16, T["z_lobby_top"], T["z_offA_top"], T["z_offB_top"], T["z_mech_top"], H):
        ax.plot([-FP / 2 - 90, -FP / 2], [zz, zz], color="#333", lw=0.8)
        ax.text(-FP / 2 - 100, zz, "%d u" % zz, fontsize=9, ha="right", va="center")
        ax.text(-FP / 2 - 250, zz, "(%.1f m)" % (zz * U_M), fontsize=7.5, ha="right", va="center", color="#666")
    # 层名标注（右侧）
    for z0, z1, lab in ((16, T["z_lobby_top"], "1F 大堂 · 挑高 2 层"),
                        (T["z_lobby_top"], T["z_offA_top"], "2F 办公层 A（144u）"),
                        (T["z_offA_top"], T["z_offB_top"], "3F 办公层 B（144u）"),
                        (T["z_offB_top"], T["z_mech_top"], "4F 设备/避难层（144u）")):
        ax.annotate(lab, xy=(FP / 2, (z0 + z1) / 2), xytext=(FP / 2 + 120, (z0 + z1) / 2),
                    fontsize=9.5, va="center", ha="left",
                    arrowprops=dict(arrowstyle="-", color="#555", lw=0.8))

    ax.set_xlim(-1500, 1550); ax.set_ylim(-260, 3050)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("楼层宽度方向（u）· 剖面：可进入楼 T1 = city_c1 的次高塔（H=%du）" % H, fontsize=9.5)
    ax.set_ylabel("标高 z（u）", fontsize=11)
    ax.set_title("图 3  竖向剖面图：大堂（挑高）→ 标准办公层 ×2 → 设备/避难层 → 上部塔身 → 天台观景层（含电梯井与停靠层）",
                 fontsize=13, pad=12)
    ax.grid(axis="y", color="#ececec", lw=0.4)
    ax.set_axisbelow(True)
    fig.tight_layout()
    p = os.path.join(outdir, "fig3_tower_section.png")
    fig.savefig(p, dpi=130); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 4 · 标准层平面图
# =====================================================================
def fig4(outdir):
    """标准层平面图：1600×1600u 楼板；核心筒 720（20%），环廊 128，外围办公进深 312。"""
    fig, ax = plt.subplots(figsize=(15, 15))
    O = 800
    CC = 360          # 核心筒半宽（720）
    CW = 128          # 环廊宽
    R0 = CC + CW      # 488 —— 环廊外沿
    # 楼板外轮廓 + 外围办公区底色
    ax.add_patch(Rectangle((-O, -O), 2 * O, 2 * O, facecolor="#f4f7fa", edgecolor="black", lw=2.2, zorder=1))
    # 环廊（core 外 128 环带）
    ax.add_patch(Rectangle((-R0, -R0), 2 * R0, 2 * R0, facecolor="#fff6d6", edgecolor="#c9a227", lw=1.0, zorder=2))
    # 核心筒
    ax.add_patch(Rectangle((-CC, -CC), 2 * CC, 2 * CC, facecolor="#e8eef4", edgecolor="#333", lw=1.8, zorder=3))
    kind_col = dict(elev="#9fd0f5", fire="#f4b6b6", lobby="#ffe08a", stair="#a5d6a7", wc="#d7c4e8", shaft="#cfcfcf")
    for nm, x0, y0, x1, y1, kind in CORE["cells"]:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=kind_col[kind], edgecolor="#333", lw=0.9, zorder=4))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, nm, ha="center", va="center", fontsize=8.5, zorder=5)
    # 电梯厅（客梯正前方 100 深 ≥ 2.4m）
    ax.add_patch(Rectangle((-340, -140), 380, 100, facecolor="#fff2cc", edgecolor="#c9a227", lw=0.9, ls="--", zorder=5))
    ax.text(-150, -90, "电梯厅（候梯 110u ≥ 2.4m）", ha="center", va="center", fontsize=8.5, zorder=6)
    ax.text(205, -170, "管井四格：强电/弱电/给排水/风井", ha="center", va="top", fontsize=7.2, color="#555", zorder=6)
    # ---- 外围办公区房间（环廊外 312 深）----
    rooms = [
        ("格子间 A", -780, 500, -430, 790, "#fff7e6"),
        ("格子间 B", -420, 500, -60, 790, "#fff7e6"),
        ("会议室", -50, 500, 400, 790, "#e8f1fb"),
        ("老板间", 500, 100, 790, 480, "#e8f1fb"),
        ("服务器机房", 500, -150, 790, 90, "#e9e9f4"),
        ("档案室", 500, -480, 790, -160, "#f3eefb"),
        ("格子间 C", -780, -790, -430, -500, "#fff7e6"),
        ("茶水间", -420, -790, -60, -500, "#eaf7e9"),
        ("打印区", -50, -790, 400, -500, "#f3eefb"),
        ("格子间 D", -790, 100, -500, 480, "#fff7e6"),
        ("卫生间（公区）", -790, -150, -500, 90, "#efe2f6"),
        ("设备小间", -790, -480, -500, -160, "#ededed"),
    ]
    for nm, x0, y0, x1, y1, col in rooms:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=col, edgecolor="#555", lw=1.0, zorder=3))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, nm, ha="center", va="center", fontsize=8, zorder=4)
    # 格子间隔板（1.35m ≈ 53u 高的隔断，平面示意为细线）
    for i in range(4):
        ax.plot([-760, -470], [520 + i * 62, 520 + i * 62], color="#b8860b", lw=1.8, zorder=4)
    for i in range(5):
        ax.plot([-750 + i * 54, -750 + i * 54], [520, 600], color="#b8860b", lw=1.8, zorder=4)
    for i in range(3):
        ax.plot([520 + i * 60, 520 + i * 60], [120, 300], color="#b8860b", lw=1.6, zorder=4)
    # 门洞（红，净宽 56u）
    doors = [(-270, 490), (-240, 490), (170, 490), (650, 490), (640, 0), (640, -360),
             (-650, 490), (-240, -490), (170, -490), (650, -490), (-490, 260), (-490, 0),
             (-240, 350), (150, 350), (-240, -350), (150, -350), (-160, 240), (60, 240),
             (240, 240), (80, -60), (260, -60), (420, -60)]
    for (dx, dy) in doors:
        ax.plot(dx, dy, marker="o", ms=7, mfc="none", mec="#d62728", mew=1.6, zorder=7)
    # ---- 轴网 ----
    for i, xx in enumerate((-800, -267, 267, 800)):
        ax.axvline(xx, color="#bbb", lw=0.6, ls="-.", zorder=0)
        ax.add_patch(Circle((xx, 865), 26, fill=False, ec="#555", lw=0.8))
        ax.text(xx, 865, str(i + 1), ha="center", va="center", fontsize=10, fontweight="bold", color="#555")
    for i, yy in enumerate((-800, -267, 267, 800)):
        ax.axhline(yy, color="#bbb", lw=0.6, ls="-.", zorder=0)
        ax.add_patch(Circle((-865, yy), 26, fill=False, ec="#555", lw=0.8))
        ax.text(-865, yy, "ABCD"[i], ha="center", va="center", fontsize=10, fontweight="bold", color="#555")
    # ---- 尺寸标注 ----
    ax.annotate("", xy=(-800, -930), xytext=(800, -930), arrowprops=dict(arrowstyle="<->", lw=1.2))
    ax.text(0, -975, "标准层 1600u（40.6m）", ha="center", fontsize=10)
    ax.annotate("", xy=(-800, 940), xytext=(-488, 940), arrowprops=dict(arrowstyle="<->", lw=1.0))
    ax.text(-644, 968, "办公进深 312u (7.9m)", ha="center", fontsize=8)
    ax.annotate("", xy=(930, -360), xytext=(930, 360), arrowprops=dict(arrowstyle="<->", lw=1.0, color="#8a6d00"))
    ax.text(965, 0, "核心筒 720u\n(18.3m)\n占层面积 20%", fontsize=8.5, va="center", color="#8a6d00")
    ax.annotate("", xy=(-930, 360), xytext=(-930, 488), arrowprops=dict(arrowstyle="<->", lw=0.9, color="#c9a227"))
    ax.text(-960, 425, "环廊 128u", fontsize=7.5, ha="right", color="#8a6d00")
    ax.text(0, -1065, "净高：办公区吊顶下 2.7m（106u）· 走廊 2.2m（87u）· 门洞净宽 56u / 高 104u · 层高 144u（3.66m）· 隔断 1.35m（53u）",
            ha="center", fontsize=8.5, color="#444")
    ax.text(0, 1010, "图 4  标准层平面图（核心筒 + 电梯厅 + 环廊 + 外围办公区；门位 ○ 与净空）", ha="center", fontsize=14)

    leg = [Rectangle((0, 0), 1, 1, fc=kind_col[k], ec="#333", label=l) for k, l in
           (("elev", "客梯"), ("fire", "消防电梯"), ("stair", "剪刀楼梯"), ("wc", "卫生间"), ("shaft", "管井"))]
    leg += [Line2D([0], [0], marker="o", mfc="none", mec="#d62728", lw=0, ms=8, label="门洞（净宽 56u）"),
            Line2D([0], [0], color="#b8860b", lw=1.8, label="格子间隔断（1.35m≈53u）"),
            Line2D([0], [0], color="#c9a227", lw=1.0, ls="--", label="电梯厅/前室边界")]
    ax.legend(handles=leg, loc="lower center", fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, -0.075), ncol=4)
    ax.set_xlim(-1050, 1100); ax.set_ylim(-1120, 1060)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    p = os.path.join(outdir, "fig4_standard_floor.png")
    fig.savefig(p, dpi=130, bbox_inches="tight"); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 5 · 可进入楼每层平面 + 路线（楼梯 / 电梯 / 环廊回路）
# =====================================================================
def fig5(outdir):
    T = DESIGN["tower"]; O = T["fp"] / 2
    floors = [("1F 大堂  z=0–288u（挑高 2 层）", ["前台", "闸机", "电梯厅", "楼层指引", "休息区", "消防控制室"], "#f3e2c7"),
              ("2F 办公层 A  z=288–432u", ["格子间", "会议室", "茶水间", "卫生间"], "#dff0ff"),
              ("3F 办公层 B  z=432–576u", ["格子间", "老板间", "机房", "打印区"], "#dff0ff"),
              ("4F 设备/避难层  z=576–720u", ["空调机组", "风机", "水箱", "配电柜"], "#e2e2e2"),
              ("天台 观景层  z=2220u", ["观景平台", "电梯机房", "冷却塔", "天线/女儿墙"], "#eefaf3")]
    fig, axes = plt.subplots(1, 5, figsize=(27, 6.8))
    for i, (ax, (title, items, col)) in enumerate(zip(axes, floors)):
        ax.add_patch(Rectangle((-O, -O), 2 * O, 2 * O, facecolor=col, edgecolor="black", lw=1.6))
        # 核心筒
        ax.add_patch(Rectangle((-360, -360), 720, 720, facecolor="#f0f0f0", edgecolor="#333", lw=1.2, ls="--"))
        # 电梯井（2 台客梯 + 消防电梯位置）
        ax.add_patch(Rectangle((-340, -340), 490, 190, facecolor="#9fd0f5", edgecolor="#1f6fb2", lw=1.2))
        ax.text(-95, -245, "电梯（停靠层）", fontsize=8.2, ha="center", va="center")
        if i not in (1, 3):     # 停靠：1F / 3F / 天台
            ax.plot(120, -170, marker="o", ms=10, mfc="none", mec="#d62728", mew=2.2, zorder=9)
            ax.annotate("电梯停靠层", xy=(120, -340), xytext=(120, -430), ha="center", fontsize=7.8, color="#b71c1c",
                        fontweight="bold")
        # 楼梯
        ax.add_patch(Rectangle((-340, 20), 300, 300, facecolor="#a5d6a7", edgecolor="#2e7d32", lw=1.0))
        ax.text(-190, 170, "剪刀楼梯", fontsize=8.2, ha="center", va="center")
        # 环廊（128 带）
        ax.add_patch(Rectangle((-488, -488), 976, 976, facecolor="none", edgecolor="#c9a227", lw=2.6))
        # 房间（外圈 6 个示意格）
        spots = [(-640, 560), (-200, 610), (200, 610), (640, 560), (-640, -600), (640, -600)]
        for k, nm in enumerate(items):
            sx, sy = spots[k % len(spots)]
            ax.add_patch(Rectangle((sx - 130, sy - 78), 260, 156, facecolor="white", edgecolor="#666", lw=0.8, alpha=0.92))
            ax.text(sx, sy, nm, fontsize=7.6, ha="center", va="center")
        # 环廊回路（橙色虚线）+ 方向箭头
        loop = [(-488, -488), (488, -488), (488, 488), (-488, 488), (-488, -488)]
        ax.plot([p[0] for p in loop], [p[1] for p in loop], color="#e67e22", lw=2.0, ls="--", zorder=8)
        ax.annotate("", xy=(-488, 200), xytext=(-488, -200), arrowprops=dict(arrowstyle="-|>", color="#e67e22", lw=1.8))
        ax.annotate("", xy=(200, -488), xytext=(-200, -488), arrowprops=dict(arrowstyle="-|>", color="#e67e22", lw=1.8))
        if i > 0:
            ax.annotate("↑ 电梯井", xy=(-95, -360), xytext=(-95, -560), ha="center", fontsize=7.5, color="#1f6fb2")
        if i < 3:
            ax.annotate("↑ 楼梯", xy=(-190, 320), xytext=(-190, 420), ha="center", fontsize=7.5, color="#2e7d32")
        ax.set_title(title, fontsize=10.5)
        ax.set_xlim(-820, 820); ax.set_ylim(-820, 820); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])

    fig.text(0.5, 0.958, "图 5  可进入楼（T1 观景塔 H=2220u，标准层 1600×1600u）每层平面与路线：电梯（1F / 3F / 天台三停靠）+ 楼梯（1F→4F）+ 环廊回路",
             ha="center", fontsize=13.5)
    fig.text(0.5, 0.03,
             "动线：① 街道 → 1F 大堂（前台/闸机/电梯厅）→ 按呼梯按钮 func_button → 轿厢门+厅门开 → 进轿厢 → 内呼「天台」→ OnReachedFloor 到层提示 → 走出天台观景平台；"
             "② 回程：天台风梯厅呼梯 → 3F 办公层 B → 环廊 → 剪刀楼梯下行至 1F 大堂；③ 楼梯为备用/绕行环：1F→2F→3F→4F 设备层（被堵的楼梯 = 强制改走电梯或绕侧室）；○ = 电梯停靠层（nav 需在井道 XY 内、与层高差 ≤30u）。",
             ha="center", fontsize=8.6, wrap=True)
    fig.tight_layout(rect=(0, 0.055, 1, 0.94))
    p = os.path.join(outdir, "fig5_enterable_floor_routes.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 6 · 俯瞰点平面 + 6 向视野示意
# =====================================================================
def fig6(outdir):
    """俯瞰点平面 + 6 向视野层次（屋顶按 1600×1600 标准层 标高 2220u）。"""
    fig = plt.figure(figsize=(20, 9.5))
    ax = fig.add_subplot(1, 2, 1)
    O = 800
    ax.add_patch(Rectangle((-O, -O), 2 * O, 2 * O, facecolor="#eef7f0", edgecolor="black", lw=1.8))
    ax.add_patch(Rectangle((-O, -O), 2 * O, 2 * O, facecolor="none", edgecolor="#2e7d32", lw=5.0))
    ax.text(-O + 20, -O + 34, "女儿墙 48u（1.22m）", fontsize=8, color="#2e7d32")
    for (x0, y0, w, h, nm) in ((-640, -560, 260, 180, "电梯机房+水箱"), (180, -600, 300, 150, "冷却塔"),
                               (420, 340, 200, 180, "空调外机"), (340, 600, 220, 110, "楼梯顶间")):
        ax.add_patch(Rectangle((x0, y0), w, h, facecolor="#cfd8dc", edgecolor="#333", lw=1.0))
        ax.text(x0 + w / 2, y0 + h / 2, nm, ha="center", va="center", fontsize=7.5)
    vx, vy = -60, 0
    ax.plot(vx, vy, marker="o", ms=12, mfc="#d62728", mec="black", zorder=9)
    ax.text(vx + 24, vy + 60, "俯瞰点\n（z=2220u）", fontsize=8.5, color="#b71c1c", fontweight="bold",
            bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.2), zorder=10)
    R = 600
    dirs = [("北 N", 90, "地标塔 + 天际线轮廓", "#b8860b"),
            ("东北 NE", 45, "街区网格 #1", "#1f6fb2"),
            ("东 E", 0, "街区网格 #2 + 街道峡谷", "#d62728"),
            ("东南 SE", -45, "街区网格 #1 屋顶群", "#1f6fb2"),
            ("南 S", -90, "街道峡谷纵深", "#d62728"),
            ("西南 SW", -135, "远景天际线 + 雾/暮色层", "#6a1b9a")]
    for nm, ang, seen, col in dirs:
        ax.add_patch(Wedge((vx, vy), R, ang - 24, ang + 24, facecolor=col, alpha=0.22, edgecolor=col, lw=1.0, zorder=3))
        a = math.radians(ang)
        ax.annotate("", xy=(vx + R * 0.94 * math.cos(a), vy + R * 0.94 * math.sin(a)),
                    xytext=(vx + 120 * math.cos(a), vy + 120 * math.sin(a)),
                    arrowprops=dict(arrowstyle="->", color=col, lw=2.0), zorder=5)
        ax.text(vx + (R + 120) * math.cos(a), vy + (R + 120) * math.sin(a), "%s\n%s" % (nm, seen),
                ha="center", va="center", fontsize=8.0, color=col, fontweight="bold",
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=1.0), zorder=6)
    ax.text(0, 980, "图 6a  屋顶俯瞰点平面：360° 6 向视野覆盖（T1 观景塔天台，z=2220u）", ha="center", fontsize=13)
    ax.set_xlim(-1300, 1300); ax.set_ylim(-1020, 1020); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.set_xlim(0, 10); ax2.set_ylim(0, 10); ax2.axis("off")
    ax2.text(5, 9.6, "图 6b  俯瞰构图三层：前景框 → 中景街区网格 → 远景天际线", ha="center", fontsize=13)
    ax2.add_patch(Rectangle((0.4, 5.9), 9.2, 3.4, facecolor="#dbeafe", edgecolor="none"))
    rng = [0.0, 0.4, 1.6, 0.6, 2.4, 0.8, 3.6, 0.9, 2.0, 0.5, 1.2, 0.3]
    for i, hh in enumerate(rng):
        ax2.add_patch(Rectangle((0.4 + i * 0.77, 5.9), 0.77, hh * 0.55, facecolor="#9fb6cf", edgecolor="none"))
    ax2.text(5, 8.15, "远景：地标塔尖顶 + 天际线轮廓（雾/黄昏压灰）", ha="center", fontsize=9, color="#1e3a5f")
    for i in range(6):
        for j in range(2):
            ax2.add_patch(Rectangle((0.6 + i * 1.55, 4.0 + j * 0.85), 1.25, 0.7,
                                    facecolor="#c7d8e8" if (i + j) % 2 else "#b3c9dd", edgecolor="white", lw=1.2))
    ax2.text(5, 5.55, "中景：≥2 个街区网格（屋顶群 + 街道缝）", ha="center", fontsize=9, color="#123a5c")
    ax2.add_patch(Rectangle((0.4, 2.2), 9.2, 1.5, facecolor="#8a9aa8", alpha=0.95, edgecolor="none"))
    ax2.add_patch(Rectangle((0.4, 3.4), 9.2, 0.5, facecolor="#6f7f8d", edgecolor="none"))
    ax2.add_patch(Rectangle((0.8, 2.9), 1.6, 0.9, facecolor="#b0bec5", edgecolor="#333"))
    ax2.text(1.6, 3.35, "电梯机房", ha="center", fontsize=8)
    ax2.plot([7.6, 7.6], [3.4, 4.6], color="#333", lw=2.4)
    ax2.text(7.9, 4.25, "天线", fontsize=8)
    ax2.text(5, 2.55, "前景：女儿墙 + 设备（框住视线，压暗）", ha="center", fontsize=9, color="white")
    ax2.annotate("", xy=(5, 6.05), xytext=(5, 8.7), arrowprops=dict(arrowstyle="->", color="#555", lw=1.2))
    ax2.text(5.2, 8.75, "视线：女儿墙/设备先成框 → 放开到街区网格 → 地标与天际线", fontsize=8.5, color="#555")

    fig.tight_layout()
    pth = os.path.join(outdir, "fig6_overlook_views.png")
    fig.savefig(pth, dpi=125); plt.close(fig)
    print("saved", pth)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"D:\L4D2_Work\_r563_final")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "figures"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fig1(a.root, a.out)
    fig2(a.out)
    fig3(a.out)
    fig4(a.out)
    fig5(a.out)
    fig6(a.out)
    print("ALL DONE ->", a.out)


if __name__ == "__main__":
    main()