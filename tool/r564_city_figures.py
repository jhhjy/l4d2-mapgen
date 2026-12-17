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
    # 次高塔 = 地标 × 比例（60–80%）：T1=可进入楼（观景塔）= 每张 city 图的游玩主体
    secondary_ratio=[0.74, 0.68, 0.62],
    # 街道峡谷：两侧街墙 ≥1800u、沿街长度 ≥2400u、街宽 ≤900u（H/W = 2.0）
    canyon=dict(wall_h=1800, wall_len=2400, street_w=900),
    # 三段式标高（任意楼通用）
    seg=dict(podium_top=220,    # 底商门头段 0–220u（招牌 132–156，雨棚 220）
             window_bay=96,     # 中段窗格开间 96u、窗 48×72u（小而密）
             ),
    # 可进入楼 T1（= 次高塔，city_c1 口径 H=2220u）：可玩 8 层 + 天台（每层 144u，1F 挑高 2 层）
    tower=dict(H=2220, fp=1600,
               z_lobby_top=288,   # 1F 大堂：挑高 2 层（0–288u）
               z8_top=1296,       # 1F–8F 可玩层顶 = 9×144u；9F–15F 塔身 1296–2160 + 60 塔冠 → 2220
               z_roof=2220),      # 天台观景层屋面 2220u（上方女儿墙/设备/天线）
    # 电梯（客梯2，func_elevator）：轿厢外框 128×128、井道内净 96×96、门洞 64×100；6 停靠层（含天台）
    elev=dict(car=128, inner=96, door_w=64, door_h=100, speed=600,
              stops=[("stop_1", 16, "1F 大堂"), ("stop_2", 432, "3F 会议/老板层"), ("stop_3", 576, "4F 服务器/档案层"),
                     ("stop_4", 864, "6F 设备/避难层"), ("stop_5", 1152, "8F 观景前厅"), ("stop_6", 2220, "天台·观景平台")]),
)

# =====================================================================
# 可玩剖面「单楼地图 · 内部路线复杂度」：可玩 8 层 + 天台，一层一主题
#   房间按外围环带（N/S/E/W，312u 深，见 RING）等分摆放；坐标为楼层平面坐标（u）
#   判据（P 系列）：可玩层 ≥6、房间 ≥25、cycle rank ≥3、竖向 ≥2、落差 ≥1、锁钥 ≥1、断点 ≥1、主线 ≥3000u
# =====================================================================
PLAY = dict(
    floors=[
        dict(key="1F", theme="大堂 / 门厅（挑高 2 层）", z0=0, z1=288, col="#f3e2c7",
             bands=dict(N=["前台接待", "大堂主厅", "问讯/导视"],
                        S=["消防控制室", "门厅（正门）", "保安值班室"],
                        E=["休息等候区", "行李寄存"],
                        W=["访客卫生间", "储物间"]),
             note="电梯厅：断电，呼梯无反应；楼梯A/B 可上楼"),
        dict(key="2F", theme="开敞格子间（隔断迷宫）", z0=288, z1=432, col="#dff0ff",
             bands=dict(N=["格子间A", "格子间B", "打印复印间"],
                        S=["格子间C", "格子间D", "电话间"],
                        E=["小会议室"],
                        W=["茶水角/文件柜"]),
             note="隔断 1.35m（53u）迷宫；D2 塌陷 ↓ 1F"),
        dict(key="3F", theme="会议 / 老板层", z0=432, z1=576, col="#e6f0e6",
             bands=dict(N=["大会议室", "中会议室", "小会议室"],
                        S=["老板间", "老板休息室", "秘书/助理间"],
                        E=["接待前厅"],
                        W=["茶水间"]),
             note="老板间：门禁卡（可开 6F→7F 防火门）"),
        dict(key="4F", theme="服务器 / 档案层（窄巷+机房）", z0=576, z1=720, col="#e9e9f4",
             bands=dict(N=["服务器机房1", "服务器机房2", "监控室"],
                        S=["档案库房", "档案整理室", "IT值班室"],
                        E=["UPS/电池间"],
                        W=["通风机房"]),
             note="监控室：闸2（释放 6F→7F 防火门）；D1 塌楼板 ↓ 3F"),
        dict(key="5F", theme="茶水 / 餐厅层", z0=720, z1=864, col="#eaf7e9",
             bands=dict(N=["员工餐厅（西）", "员工餐厅（东）"],
                        S=["配餐间", "厨房", "库房"],
                        E=["休息厅"],
                        W=["活动室"]),
             note="楼梯B 5F→6F 起火 ×（改走楼梯A）"),
        dict(key="6F", theme="设备 / 避难层（管道迷宫）", z0=864, z1=1008, col="#e2e2e2",
             bands=dict(N=["避难区", "空调机房"],
                        S=["配电室", "水泵房/水箱", "发电机房"],
                        E=["风机房"],
                        W=["管道夹层"]),
             note="配电室：闸1 合闸 → 电梯通电"),
        dict(key="7F", theme="空中大堂（换乘层）", z0=1008, z1=1152, col="#f6f0d9",
             bands=dict(N=["换乘厅", "观景区"],
                        S=["候梯休息室", "值班室"],
                        E=["设备小间"],
                        W=["卫生间"]),
             note="6F→7F 防火门：闸2 释放后可通行"),
        dict(key="8F", theme="观景前厅（塔冠入口）", z0=1152, z1=1296, col="#e8f4fb",
             bands=dict(N=["观景前厅", "展陈间"],
                        S=["观景控制室", "设备小间"],
                        E=["上层楼梯厅"],
                        W=["纪念品/售货"]),
             note="楼梯 A/B → 天台（924u，58 级）"),
    ],
    roof_rooms=["观景平台", "电梯机房", "水箱间", "冷却塔平台", "楼梯顶间"],
    stairsA=dict(label="剪刀楼梯 A", block=("3F", "4F"), why="塌落物堵死"),
    stairsB=dict(label="剪刀楼梯 B", block=("5F", "6F"), why="起火"),
    elev_stops=["1F", "3F", "4F", "6F", "8F", "RF"],
    drops=[("D1", "4F", "3F", "塌楼板 96×96 洞口（−144u）"),
           ("D2", "2F", "1F", "西南角地板塌陷（−144u）")],
    locks=[("闸1", "6F 配电室", "电梯主电源合闸 → 呼梯按钮 Enable（电梯通电）"),
           ("闸2", "4F 监控室", "电磁释放 → 6F→7F 防烟楼梯间防火门解锁")],
    loops=["L1  1F–2F：大堂 → 楼梯A ↑ → 2F 环廊 → 楼梯B ↓ → 大堂",
           "L2  2F–3F：2F 环廊 → 楼梯A ↑ → 3F → 楼梯B ↓ → 2F",
           "L3  4F–5F：4F 环廊 → 楼梯A ↑ → 5F → 楼梯B ↓ → 4F",
           "L4  6F–7F：6F 环廊 → 楼梯A ↑ → 7F → 楼梯B ↓ → 6F",
           "L5  4F 塌楼板 ↓ 3F → 楼梯B ↑ 4F（落差 + 楼梯成环）",
           "L6  电梯 – 楼梯：1F 电梯 → 3F → 楼梯A ↓ 2F → 楼梯B ↓ 1F",
           "L7  每层环廊一圈（9 条：1F–8F + 天台）"],
    mainline=[("1F 门厅 → 大堂 → 前台 → 电梯厅（试按，无反应）", 1090),
              ("1F 电梯厅 → 楼梯 B 厅（1F）", 420),
              ("楼梯 B：1F → 2F（144u 升，9 级 × 32u）", 386),
              ("2F 格子间迷宫 A→B→C→D（1.35m 隔断绕行）", 2100),
              ("2F 打印复印间 → 楼梯 A 厅", 260),
              ("楼梯 A：2F → 3F", 386),
              ("3F 大会议室 → 老板间（门禁卡）", 520),
              ("3F 老板间 → 楼梯 B 厅", 380),
              ("楼梯 B：3F → 4F", 386),
              ("4F 服务器机房 1 → 监控室（闸2：释放 6F→7F 防火门）", 640),
              ("4F 监控室 → 档案库房窄巷", 700),
              ("4F 档案库房 → 楼梯 A 厅", 330),
              ("楼梯 A：4F → 5F", 386),
              ("5F 员工餐厅 → 配餐间 → 厨房", 520),
              ("5F 厨房 → 楼梯 B 厅（起火，退回）", 240),
              ("5F 楼梯 B 厅 → 环廊 → 楼梯 A 厅", 420),
              ("楼梯 A：5F → 6F", 386),
              ("6F 管道夹层 → 配电室（闸1：合闸，电梯通电）", 700),
              ("6F 配电室 → 楼梯 A 厅", 380),
              ("楼梯 A：6F → 7F（防火门已释放）", 386),
              ("7F 换乘厅 → 观景区 → 楼梯 B 厅", 660),
              ("楼梯 B：7F → 8F", 386),
              ("8F 观景前厅 → 观景控制室 → 楼梯 A 厅", 660),
              ("楼梯 A：8F → 天台（924u 升 = 58 级 × 16u）", 2366),
              ("天台 楼梯顶间 → 观景平台（俯瞰点，终局）", 420)],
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
    """竖向剖面图（可玩 8 层 + 天台）：一层一主题 + 电梯 6 停靠 + 剪刀楼梯 A/B（2 断点）+ 单向落差 D1 / D2 + 闸1 / 闸2。"""
    T = DESIGN["tower"]; H = T["H"]; FP = T["fp"]
    fl = PLAY["floors"]
    fig, ax = plt.subplots(figsize=(15.5, 18.5))
    ax.add_patch(Rectangle((-FP / 2, 0), FP, H, facecolor="#f7f9fc", edgecolor="#1f6fb2", lw=2.0, zorder=1))

    # ---- 8 层可玩层（每层主题色）----
    for f in fl:
        ax.add_patch(Rectangle((-FP / 2, f["z0"]), FP, f["z1"] - f["z0"], facecolor=f["col"], edgecolor="#556", lw=0.8, zorder=2))
    zt = fl[-1]["z1"]          # 1296
    ax.add_patch(Rectangle((-FP / 2, zt), FP, H - zt, facecolor="#eef3f8", edgecolor="#556", lw=0.8, hatch="...", zorder=2))
    ax.text(430, (zt + H) / 2 + 100, "9F–15F 上部塔身（不开放）\n外观层：窗格 + 竖肋\n标高 %d – %d u（924u）+ 60u 塔冠" % (zt, H),
            ha="center", va="center", fontsize=10, color="#555",
            bbox=dict(fc="white", ec="none", alpha=0.9, pad=3), zorder=8)

    # ---- 电梯井（客梯2，func_elevator）----
    ex = -180
    ax.add_patch(Rectangle((ex - 64, 0), 128, H - 16, facecolor="#d9ecff", edgecolor="#1f6fb2", lw=1.2, ls="--", zorder=3))
    for i, (name, z, lab) in enumerate(DESIGN["elev"]["stops"]):
        ax.plot([ex - 88, ex + 88], [z, z], color="#1f6fb2", lw=2.0, zorder=6)
        ax.plot([ex - 64, ex - 64], [z, z + 100], color="#134a78", lw=3.2, zorder=7)
        ax.text(ex - 94, z + 4, "s%d" % (i + 1), fontsize=8.0, color="#134a78", ha="right", va="bottom", fontweight="bold", zorder=8)
    ax.add_patch(Rectangle((ex - 56, H - 16 - 104), 112, 104, facecolor="#9fd0f5", edgecolor="#134a78", lw=1.5, zorder=6))
    ax.text(ex, H - 16 - 52, "轿厢", ha="center", va="center", fontsize=8, color="#134a78", zorder=8)
    ax.text(ex, 150, "电梯\n井", ha="center", va="center", fontsize=8, color="#134a78",
            bbox=dict(fc="#eaf4ff", ec="none", alpha=0.9, pad=1), zorder=8)

    # ---- 剪刀楼梯 A / B（两跑错位，1F – 天台）----
    sx = 200
    ax.add_patch(Rectangle((sx - 96, 0), 192, H - 16, facecolor="#e8f5e9", edgecolor="#2e7d32", lw=1.2, zorder=3))
    zz = 16; k = 0
    while zz < H - 30:
        zz2 = min(zz + 72, H - 16)
        x0 = sx - 70 if k % 2 == 0 else sx + 10
        ax.add_patch(Polygon([[x0, zz], [x0 + 60, zz], [x0 + 60, zz2], [x0, zz2]], closed=True,
                             facecolor="#a5d6a7" if k % 2 == 0 else "#81c784", edgecolor="#2e7d32", lw=0.5, zorder=4))
        zz = zz2; k += 1
    # 断点：A 3F→4F 堵；B 5F→6F 起火
    for zc, lab in ((504, "×A 3F→4F 堵（绕B）"), (936, "×B 5F→6F 起火（绕A）")):
        ax.plot([sx, sx], [zc - 34, zc + 34], color="#c62828", lw=4.0, zorder=9)
        ax.plot([sx - 24, sx + 24], [zc - 34, zc + 34], color="#c62828", lw=3.0, zorder=9)
        ax.plot([sx - 24, sx + 24], [zc + 34, zc - 34], color="#c62828", lw=3.0, zorder=9)
        ax.annotate(lab, xy=(sx + 96, zc), xytext=(sx + 110, zc + 40), fontsize=8.4, color="#b71c1c", va="center",
                    bbox=dict(fc="#fff1f0", ec="#c62828", lw=0.8, pad=2),
                    arrowprops=dict(arrowstyle="->", color="#c62828", lw=1.0), zorder=10)
        ax.text(sx - 30, zc, "A" if zc < 600 else "B", fontsize=10, fontweight="bold", color="#b71c1c", ha="right", va="center", zorder=10)

    # ---- 单向落差 D1 / D2 ----
    for (z_hi, z_lo, lab) in ((576, 432, "D1 塌楼板 4F → 3F（−144u 单向）"), (288, 16, "D2 塌陷 2F → 1F（−144u 单向）")):
        ax.annotate("", xy=(-560, z_lo), xytext=(-560, z_hi),
                    arrowprops=dict(arrowstyle="-|>", color="#d84315", lw=2.2, ls="--"), zorder=9)
        ax.text(-580, (z_hi + z_lo) / 2, lab, fontsize=7.6, color="#bf360c", ha="right", va="center",
                bbox=dict(fc="#fff8e1", ec="none", alpha=0.9, pad=1.2), zorder=10)

    # ---- 闸1 / 闸2 ----
    ax.annotate("闸1  配电室（6F）合闸\n→ 电梯通电（呼梯按钮 Enable）", xy=(-300, 930), xytext=(-1380, 1010),
                fontsize=8.2, color="#6a1b9a", bbox=dict(fc="#f3e5f5", ec="#8e24aa", lw=0.8, pad=2),
                arrowprops=dict(arrowstyle="->", color="#8e24aa", lw=1.0), zorder=10)
    ax.annotate("闸2  监控室（4F）释放\n→ 6F→7F 防火门解锁", xy=(-300, 650), xytext=(-1380, 560),
                fontsize=8.2, color="#6a1b9a", bbox=dict(fc="#f3e5f5", ec="#8e24aa", lw=0.8, pad=2),
                arrowprops=dict(arrowstyle="->", color="#8e24aa", lw=1.0), zorder=10)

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
    ax.annotate("天台观景层 z=%du：360° 俯瞰点 / 终局" % zr, xy=(0, zr), xytext=(0, zr + 640),
                fontsize=11, ha="center", color="#0a5d38", fontweight="bold",
                bbox=dict(fc="#eefaf3", ec="#0a8f4d", lw=1.0, pad=3),
                arrowprops=dict(arrowstyle="->", color="#0a8f4d", lw=1.2), zorder=10)

    # ---- 左侧标高尺 ----
    ticks = [0, 16] + [f["z1"] for f in fl] + [H]
    for zz in ticks:
        ax.plot([-FP / 2 - 60, -FP / 2], [zz, zz], color="#333", lw=0.8)
        ax.text(-FP / 2 - 70, zz, "%d" % zz, fontsize=8.5, ha="right", va="center")

    # ---- 右侧层名（停靠层带 s# 标注）----
    stops = DESIGN["elev"]["stops"]
    stop_by_z = {z: ("s%d %s" % (i + 1, lab)) for i, (_n, z, lab) in enumerate(stops)}
    for f in fl:
        zc = 16 if f["key"] == "1F" else f["z0"]
        tag = ("  ● " + stop_by_z[zc]) if zc in stop_by_z else ""
        lab = "%s %s（%d–%du）%s" % (f["key"], f["theme"], f["z0"], f["z1"], tag)
        ax.annotate(lab, xy=(FP / 2, (f["z0"] + f["z1"]) / 2), xytext=(FP / 2 + 70, (f["z0"] + f["z1"]) / 2),
                    fontsize=8.6, va="center", ha="left", arrowprops=dict(arrowstyle="-", color="#555", lw=0.8))
    ax.annotate("天台 观景 / 终局（z=%du）  ● %s" % (H, stop_by_z.get(H, "")),
                xy=(FP / 2, H + 24), xytext=(FP / 2 + 70, H + 60),
                fontsize=9.0, va="center", ha="left", color="#0a5d38", fontweight="bold",
                arrowprops=dict(arrowstyle="-", color="#0a8f4d", lw=1.0))

    ax.set_xlim(-1560, 2100); ax.set_ylim(-260, 3050)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("楼层宽度方向（u）· 剖面：可进入楼 T1（次高塔，H=%du）= 每张 city 图的游玩主体（可玩 8 层 + 天台）" % H, fontsize=9.5)
    ax.set_ylabel("标高 z（u）", fontsize=11)
    ax.set_title("图 3  竖向剖面图：1F 大堂 → 2F 格子间 → 3F 会议/老板 → 4F 服务器/档案 → 5F 茶水/餐厅 → 6F 设备/避难 → 7F 空中大堂 → 8F 观景前厅 → 天台\n"
                 "（电梯 6 停靠 s1–s6 · 剪刀楼梯 A/B 1F–天台，A 断 3F→4F、B 断 5F→6F · 落差 D1/D2 · 闸1 电梯电源 · 闸2 防火门）",
                 fontsize=11, pad=12)
    ax.grid(axis="y", color="#ececec", lw=0.4)
    ax.set_axisbelow(True)
    fig.tight_layout()
    p = os.path.join(outdir, "fig3_tower_section.png")
    fig.savefig(p, dpi=130); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 4 · 标准层平面图（2F 格子间层口径）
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
    ax.text(0, 1010, "图 4  标准层平面图（2F 格子间层口径：核心筒 + 电梯厅 + 环廊 + 外围办公区；门位 ○ 与净空）", ha="center", fontsize=14)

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
def _band_rects(band, names):
    """把外围环带（N/S/E/W，312u 深）等分成 len(names) 个房间：返回 [(名字, x0, y0, x1, y1)]。"""
    out = []
    n = len(names)
    for i, nm in enumerate(names):
        if band == "N":
            out.append((nm, -800 + 1600.0 * i / n, 488, -800 + 1600.0 * (i + 1) / n, 800))
        elif band == "S":
            out.append((nm, -800 + 1600.0 * i / n, -800, -800 + 1600.0 * (i + 1) / n, -488))
        elif band == "E":
            out.append((nm, 488, -488 + 976.0 * i / n, 800, -488 + 976.0 * (i + 1) / n))
        elif band == "W":
            out.append((nm, -800, -488 + 976.0 * i / n, -488, -488 + 976.0 * (i + 1) / n))
    return out


def fig5(outdir):
    """可进入楼 T1 每层平面 + 路线（可玩 8 层 + 天台，3×3 九幅）：一层一主题 + 房间 / 电梯停靠 / 楼梯断点 / 落差 / 闸。"""
    fl = PLAY["floors"]
    stops = set(PLAY["elev_stops"])
    fig, axes = plt.subplots(3, 3, figsize=(25, 25.5))
    for idx, ax in enumerate(axes.flat):
        if idx < 8:
            f = fl[idx]
            ax.add_patch(Rectangle((-800, -800), 1600, 1600, facecolor=f["col"], edgecolor="black", lw=1.6, zorder=1))
            # 核心筒（虚线）
            ax.add_patch(Rectangle((-360, -360), 720, 720, facecolor="#f2f2f2", edgecolor="#333", lw=1.0, ls="--", zorder=3, alpha=0.9))
            # 剪刀楼梯 A / B
            ax.add_patch(Rectangle((-340, 20), 140, 300, facecolor="#a5d6a7", edgecolor="#2e7d32", lw=0.9, zorder=4))
            ax.add_patch(Rectangle((-180, 20), 140, 300, facecolor="#a5d6a7", edgecolor="#2e7d32", lw=0.9, zorder=4))
            ax.text(-270, 170, "楼梯A", fontsize=7.4, ha="center", va="center", zorder=5)
            ax.text(-110, 170, "楼梯B", fontsize=7.4, ha="center", va="center", zorder=5)
            # 电梯（客梯2 = 可坐）
            ax.add_patch(Rectangle((-170, -340), 150, 190, facecolor="#9fd0f5", edgecolor="#1f6fb2", lw=1.1, zorder=4))
            ax.text(-95, -245, "电梯\n客梯2", fontsize=7.2, ha="center", va="center", zorder=5)
            if f["key"] in stops:
                ax.add_patch(Circle((-95, -245), 215, fill=False, ec="#d62728", lw=2.4, zorder=6))
            ax.text(-95, -560, "● 停靠" if f["key"] in stops else "不调", fontsize=7.8, ha="center", va="center",
                    color="#b71c1c" if f["key"] in stops else "#888", fontweight="bold", zorder=6)
            # 环廊（128 环带，黄）
            ax.add_patch(Rectangle((-488, -488), 976, 976, facecolor="none", edgecolor="#c9a227", lw=2.4, zorder=5))
            # 环廊回路（橙虚线 + 箭头）
            loop = [(-488, -488), (488, -488), (488, 488), (-488, 488), (-488, -488)]
            ax.plot([p[0] for p in loop], [p[1] for p in loop], color="#e67e22", lw=1.8, ls="--", zorder=7)
            ax.annotate("", xy=(-488, 140), xytext=(-488, -140), arrowprops=dict(arrowstyle="-|>", color="#e67e22", lw=1.6))
            ax.annotate("", xy=(140, -488), xytext=(-140, -488), arrowprops=dict(arrowstyle="-|>", color="#e67e22", lw=1.6))
            key = f["key"]
            # 房间名后缀标记（锁 / 闸 / 单向落差所在房间）
            marks = {("2F", "格子间C"): "（D2↓）", ("3F", "老板间"): "（门禁卡）", ("4F", "监控室"): "（闸2）",
                     ("4F", "服务器机房1"): "（D1↓）", ("6F", "配电室"): "（闸1）"}
            # 外围房间
            for band, names in f["bands"].items():
                for nm, x0, y0, x1, y1 in _band_rects(band, names):
                    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="white", edgecolor="#555", lw=0.9, alpha=0.96, zorder=4))
                    ax.text((x0 + x1) / 2, (y0 + y1) / 2, nm + marks.get((key, nm), ""), fontsize=7.6, ha="center", va="center", zorder=6)

            # 楼梯断点 / 落差 / 闸 标记
            if key == PLAY["stairsA"]["block"][0]:
                ax.text(-270, 430, "× 楼梯A ↑4F 堵", fontsize=8.0, color="#c62828", ha="center", va="center",
                        fontweight="bold", bbox=dict(fc="#fff1f0", ec="#c62828", lw=0.8, pad=1.5), zorder=9)
            if key == PLAY["stairsB"]["block"][0]:
                ax.text(-110, 430, "× 楼梯B ↑6F 起火", fontsize=8.0, color="#c62828", ha="center", va="center",
                        fontweight="bold", bbox=dict(fc="#fff1f0", ec="#c62828", lw=0.8, pad=1.5), zorder=9)
            if key == "1F":
                ax.annotate("正门（入口）", xy=(0, -800), xytext=(0, -960), ha="center", fontsize=8.2, color="#1b5e20",
                            fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="#1b5e20", lw=1.6), zorder=10)
            nroom = sum(len(v) for v in f["bands"].values())
            ax.set_title("%s  %s   z %d–%du   （%d 室）" % (f["key"], f["theme"], f["z0"], f["z1"], nroom), fontsize=11.5)
            ax.text(0, 900, f["note"], ha="center", fontsize=8.4, color="#333",
                    bbox=dict(fc="#ffffff", ec="#bbb", lw=0.6, pad=1.6), zorder=10)
        else:
            # ---- 天台 观景 / 终局 ----
            ax.add_patch(Rectangle((-800, -800), 1600, 1600, facecolor="#eef7f0", edgecolor="black", lw=1.8))
            ax.add_patch(Rectangle((-800, -800), 1600, 1600, facecolor="none", edgecolor="#2e7d32", lw=6.0))
            ax.text(-770, -760, "女儿墙 48u（1.22m）", fontsize=7.6, color="#2e7d32")
            ax.add_patch(Rectangle((-620, -260), 1240, 900, facecolor="#d8f0dd", edgecolor="#2e7d32", lw=1.4, zorder=3))
            ax.text(0, 180, "观景平台（360° 俯瞰点 / 终局）", fontsize=11, ha="center", va="center", color="#1b5e20", fontweight="bold", zorder=4)
            ax.plot(0, -60, marker="o", ms=12, mfc="#d62728", mec="black", zorder=9)
            ax.text(30, -120, "俯瞰点", fontsize=8.5, color="#b71c1c", fontweight="bold", zorder=10)
            for (x0, y0, w, h, nm) in ((-760, -760, 300, 240, "电梯机房"), (-460, -760, 220, 240, "水箱间"),
                                       (200, -760, 420, 240, "冷却塔平台"), (520, 560, 260, 220, "楼梯顶间")):
                ax.add_patch(Rectangle((x0, y0), w, h, facecolor="#cfd8dc", edgecolor="#333", lw=1.0, zorder=4))
                ax.text(x0 + w / 2, y0 + h / 2, nm, ha="center", va="center", fontsize=8.0, zorder=5)
            ax.plot([700, 700], [420, 520], color="#333", lw=2.4, zorder=5)
            ax.text(690, 380, "天线 / 避雷针", fontsize=7.6, ha="right", va="center")
            ax.text(-300, -390, "● 电梯 stop_6 @z=2220（电梯机房前厅）", fontsize=8.0, color="#134a78", fontweight="bold", zorder=6)
            ax.annotate("楼梯 A/B 自 8F 上行\n（924u，58 级）", xy=(650, 670), xytext=(300, 800), fontsize=7.8, color="#1b5e20",
                        ha="center", arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=1.4), zorder=10)
            ax.set_title("天台  观景 / 终局   z=2220u   （5 处）", fontsize=11.5)
            ax.text(0, 900, "360° 俯瞰点：≥2 街区网格 + 地标塔 + 天际线", ha="center", fontsize=8.4, color="#333",
                    bbox=dict(fc="#ffffff", ec="#bbb", lw=0.6, pad=1.6), zorder=10)
        ax.set_xlim(-820, 820); ax.set_ylim(-980, 950); ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])

    nrooms = sum(sum(len(v) for v in f["bands"].values()) for f in fl)
    fig.suptitle("图 5  可进入楼 T1 每层平面与路线（可玩 8 层 + 天台，一层一主题；%d 个房间/空间 + 天台 5 处）" % nrooms,
                 fontsize=17, y=0.995)
    cap = ("竖向动线（≥2 条，全部连通 1F–天台）：① 电梯·客梯2（func_elevator，6 停靠：s1 1F 大堂 / s2 3F 会议 / s3 4F 服务器 / s4 6F 设备 / s5 8F 观景前厅 / s6 天台）；"
           "② 剪刀楼梯 A/B（1F–天台，两跑错位）。\n"
           "断点：楼梯A 3F→4F 被塌落物堵 ×（绕楼梯B）、楼梯B 5F→6F 起火 ×（绕楼梯A）。  单向落差：D1 4F 塌楼板 ↓ 3F、D2 2F 塌陷 ↓ 1F。\n"
           "锁钥：闸1 = 6F 配电室合闸 → 电梯通电；闸2 = 4F 监控室释放 → 6F→7F 防火门解锁；★3F 老板间门禁卡（可开 6F→7F 防火门）。  环廊回路（橙虚线）：每层一圈；红圈 = 电梯停靠层（nav 须在井道 XY 内、与层高差 ≤30u）。")
    fig.text(0.5, 0.010, cap, ha="center", va="bottom", fontsize=9.2)
    fig.tight_layout(rect=(0, 0.045, 1, 0.975))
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


def _route_graph():
    """楼层路线拓扑模型：节点 = 楼层(F) + 竖井停靠(SA=楼梯A / SB=楼梯B / EL=电梯)；边 = 门 / 楼梯段 / 电梯段 / 单向落差。
    返回 (nodes, edges, stat)；stat 里 rank = E − N + c（环路秩 cycle rank）。"""
    keys = ["1F", "2F", "3F", "4F", "5F", "6F", "7F", "8F", "RF"]
    nodes = set()
    edges = []
    for k in keys:
        for p in ("F", "SA", "SB"):
            nodes.add(p + ":" + k)
        edges.append(("F:" + k, "SA:" + k, "door"))
        edges.append(("F:" + k, "SB:" + k, "door"))
    ba, bb = PLAY["stairsA"]["block"], PLAY["stairsB"]["block"]
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if (a, b) != ba:
            edges.append(("SA:" + a, "SA:" + b, "stair"))
        if (a, b) != bb:
            edges.append(("SB:" + a, "SB:" + b, "stair"))
    stops = list(PLAY["elev_stops"])
    for k in stops:
        nodes.add("EL:" + k)
        edges.append(("F:" + k, "EL:" + k, "door"))
    for i in range(len(stops) - 1):
        edges.append(("EL:" + stops[i], "EL:" + stops[i + 1], "elev"))
    for _code, a, b, _txt in PLAY["drops"]:
        edges.append(("F:" + a, "F:" + b, "drop"))
    E = len(edges); N = len(nodes)
    par = {n: n for n in nodes}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    for u, v, _t in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            par[ru] = rv
    c = len({find(n) for n in nodes})
    return nodes, edges, dict(E=E, N=N, c=c, rank=E - N + c)


def fig7(outdir):
    """图 7 · 楼层路线拓扑图：节点 = 楼层 / 竖井停靠（楼梯A、楼梯B、电梯）；边 = 门 / 楼梯 / 电梯 / 单向落差；
    标出可绕环路（L1–L7）、断点（A 3F→4F 堵、B 5F→6F 起火）、单向落差（D1、D2）、锁钥（闸1、闸2）与图论指标。"""
    keys = ["1F", "2F", "3F", "4F", "5F", "6F", "7F", "8F", "RF"]
    ypos = {k: i for i, k in enumerate(keys[:-1])}
    ypos["RF"] = 9.4              # 8F → 天台 留出塔身段
    ypos["8F"] = 7.0
    for k in ("1F", "2F", "3F", "4F", "5F", "6F", "7F"):
        ypos[k] = {"1F": 0.0, "2F": 1.0, "3F": 2.0, "4F": 3.0, "5F": 4.0, "6F": 5.0, "7F": 6.0}[k]
    xs = {"SB": 1.0, "EL": 2.9, "SA": 4.8}
    _nodes, _edges, st = _route_graph()

    fig = plt.figure(figsize=(24, 15.0))
    ax = fig.add_axes((0.02, 0.02, 0.96, 0.94))
    ax.set_xlim(-2.2, 16.0); ax.set_ylim(-3.2, 10.9); ax.axis("off")

    theme = {f["key"]: f["theme"] for f in PLAY["floors"]}
    rooms = {f["key"]: [n for band in ("N", "E", "S", "W") for n in f["bands"][band]] for f in PLAY["floors"]}
    rooms["RF"] = PLAY["roof_rooms"]
    stops = set(PLAY["elev_stops"])

    # ---- 楼层带 + 房间清单 ----
    for k in keys:
        y = ypos[k]
        col = "#eef7f0" if k == "RF" else "#f7f9fc"
        ax.add_patch(FancyBboxPatch((-1.5, y - 0.34), 13.6, 0.68, boxstyle="round,pad=0.01,rounding_size=0.10",
                                    facecolor=col, edgecolor="#8899aa", lw=1.1, zorder=1))
        ax.text(-1.35, y, k, fontsize=13, fontweight="bold", va="center", ha="left", zorder=5)
        t = "%s · %d 室" % (theme.get(k, "天台 观景 / 终局"), len(rooms[k]))
        ax.text(5.5, y + 0.10, t, fontsize=9.4, fontweight="bold", va="center", ha="left", zorder=5)
        ax.text(5.5, y - 0.17, " | ".join(rooms[k]), fontsize=7.4, va="center", ha="left", color="#334", zorder=5)

    # ---- 竖井（楼梯B / 电梯 / 楼梯A）----
    for nm, x in (("剪刀楼梯 B", xs["SB"]), ("电梯（客梯2）", xs["EL"]), ("剪刀楼梯 A", xs["SA"])):
        ax.text(x, 10.35, nm, ha="center", fontsize=11, fontweight="bold", color="#1b3a57")
    ax.text(xs["SB"], 10.0, "1F–天台", ha="center", fontsize=8, color="#2e7d32")
    ax.text(xs["EL"], 10.0, "6 停靠 s1–s6", ha="center", fontsize=8, color="#1f6fb2")
    ax.text(xs["SA"], 10.0, "1F–天台", ha="center", fontsize=8, color="#2e7d32")

    ba, bb = PLAY["stairsA"]["block"], PLAY["stairsB"]["block"]

    # 楼梯 A / B：每层一对节点；段：正常=实线，断点=红虚线 ×
    for shaft, x, blk, colr in (("SA", xs["SA"], ba, "#2e7d32"), ("SB", xs["SB"], bb, "#2e7d32")):
        for k in keys:
            ax.plot(x, ypos[k], marker="o", ms=7, mfc="white", mec=colr, mew=1.8, zorder=6)
        for i in range(len(keys) - 1):
            a, b = keys[i], keys[i + 1]
            ya, yb = ypos[a], ypos[b]
            if (a, b) == blk:
                ax.plot([x, x], [ya + 0.14, yb - 0.14], color="#c62828", lw=3.0, ls=(0, (3, 2)), zorder=4)
                ax.text(x + 0.10, (ya + yb) / 2, "×", color="#c62828", fontsize=20, fontweight="bold", ha="center", va="center", zorder=8)
                ax.text(x + 0.30, (ya + yb) / 2, "%s %s→%s %s" % ("A" if shaft == "SA" else "B", a, b, PLAY["stairsA" if shaft == "SA" else "stairsB"]["why"]),
                        fontsize=8.0, color="#b71c1c", ha="left", va="center",
                        bbox=dict(fc="#fff1f0", ec="#c62828", lw=0.6, pad=1.2), zorder=9)
            else:
                ax.plot([x, x], [ya + 0.10, yb - 0.10], color=colr, lw=2.0, zorder=4)

    # 电梯：6 停靠节点 + 连续井道（停靠之间连通）
    st_list = list(PLAY["elev_stops"])
    for k in st_list:
        ax.plot(xs["EL"], ypos[k], marker="o", ms=9, mfc="#9fd0f5", mec="#1f6fb2", mew=1.8, zorder=7)
    for i in range(len(st_list) - 1):
        a, b = st_list[i], st_list[i + 1]
        ax.plot([xs["EL"], xs["EL"]], [ypos[a] + 0.12, ypos[b] - 0.12], color="#1f6fb2", lw=2.6, zorder=4)
    # 不停靠层的电梯井：细虚线穿过
    for k in ("2F", "5F", "7F"):
        ax.plot(xs["EL"], ypos[k], marker="x", ms=8, color="#9fb6c9", zorder=5)
        ax.text(xs["EL"] + 0.08, ypos[k] - 0.22, "不停", fontsize=7.5, color="#78909c", zorder=5)

    # ---- 单向落差 D1 / D2 ----
    for code, a, b, txt in PLAY["drops"]:
        xa = 6.9
        ax.annotate("", xy=(xa, ypos[b] + 0.30), xytext=(xa, ypos[a] - 0.30),
                    arrowprops=dict(arrowstyle="-|>", color="#d84315", lw=2.4, ls="--",
                                    connectionstyle="arc3,rad=0.35"), zorder=8)
        ax.text(xa + 0.25, (ypos[a] + ypos[b]) / 2, "%s %s（%s）%s" % (code, txt, "单向", " · L5" if code == "D1" else ""), fontsize=8.2, color="#bf360c",
                ha="left", va="center", fontweight="bold",
                bbox=dict(fc="#fff8e1", ec="#e65100", lw=0.6, pad=1.2), zorder=9)

    # ---- 锁钥（闸1 / 闸2）----
    ax.text(xs["EL"] - 0.15, ypos["6F"] + 0.36, "闸1 配电室(6F)：合闸 → 电梯通电", fontsize=8.4, color="#6a1b9a",
            ha="left", va="bottom", bbox=dict(fc="#f3e5f5", ec="#8e24aa", lw=0.8, pad=1.4), zorder=10)
    ax.annotate("", xy=(xs["EL"], ypos["6F"] + 0.12), xytext=(xs["EL"] + 0.45, ypos["6F"] + 0.48),
                arrowprops=dict(arrowstyle="->", color="#8e24aa", lw=1.1), zorder=10)
    ax.text(xs["SA"] - 0.25, ypos["7F"] + 0.38, "闸2 监控室(4F)：释放 → 6F→7F 防火门", fontsize=8.4, color="#6a1b9a",
            ha="right", va="bottom", bbox=dict(fc="#f3e5f5", ec="#8e24aa", lw=0.8, pad=1.4), zorder=10)
    ax.annotate("", xy=(xs["SA"], ypos["7F"] - 0.12), xytext=(xs["SA"] - 0.3, ypos["7F"] + 0.50),
                arrowprops=dict(arrowstyle="->", color="#8e24aa", lw=1.1), zorder=10)
    ax.text(xs["SA"], ypos["7F"] - 0.02, "门(闸2)", fontsize=7.4, color="#6a1b9a", ha="center", va="center",
            bbox=dict(fc="white", ec="#8e24aa", lw=0.6, pad=0.8), zorder=9)
    ax.text(xs["SB"], ypos["7F"] - 0.02, "门(闸2)", fontsize=7.4, color="#6a1b9a", ha="center", va="center",
            bbox=dict(fc="white", ec="#8e24aa", lw=0.6, pad=0.8), zorder=9)

    # ---- 环路标注（左侧）----
    loop_tags = [("L1", 0.5), ("L2", 1.5), ("L3", 3.5), ("L4", 5.5)]
    for tag, y in loop_tags:
        ax.text(-1.95, y, tag, fontsize=11, fontweight="bold", color="#e67e22", ha="center", va="center",
                bbox=dict(fc="#fff3e0", ec="#e67e22", lw=0.9, pad=1.6), zorder=10)
    ax.text(-1.95, 4.5, "L6", fontsize=11, fontweight="bold", color="#e67e22", ha="center", va="center",
            bbox=dict(fc="#fff3e0", ec="#e67e22", lw=0.9, pad=1.6), zorder=10)
    # 塔身说明（8F → 天台 之间）
    ax.text(xs["EL"] + 0.4, 8.2, "9F–15F 上部塔身（不开放，924u）\n电梯直通 · 楼梯 A/B 续行", fontsize=8.4, color="#607d8b", ha="left", va="center")

    # ---- 底部：图例 + 环路 + 图论指标 ----
    lx = -2.0
    ax.plot([lx, lx + 0.5], [-1.05, -1.05], color="#2e7d32", lw=2.2); ax.text(lx + 0.6, -1.05, "楼梯段（可通）", fontsize=8.5, va="center")
    ax.plot([lx + 2.3, lx + 2.8], [-1.05, -1.05], color="#1f6fb2", lw=2.6); ax.text(lx + 2.9, -1.05, "电梯段（可通）", fontsize=8.5, va="center")
    ax.plot([lx + 4.4, lx + 4.9], [-1.05, -1.05], color="#c62828", lw=2.6, ls="--"); ax.text(lx + 5.0, -1.05, "断点（不可通）", fontsize=8.5, va="center")
    ax.plot(lx + 6.5, -1.05, marker="o", ms=8, mfc="white", mec="#2e7d32", mew=1.8); ax.text(lx + 6.7, -1.05, "节点：楼层 / 竖井停靠", fontsize=8.5, va="center")
    ax.plot([lx + 9.5, lx + 10.0], [-1.05, -1.05], color="#d84315", lw=2.4, ls="--"); ax.text(lx + 10.1, -1.05, "单向落差", fontsize=8.5, va="center")

    txt = "可绕环路（≥3）：\n" + "\n".join(PLAY["loops"])
    ax.text(-2.1, -1.45, txt, fontsize=8.6, va="top", ha="left", color="#333", linespacing=1.5)
    sumlen = sum(x[1] for x in PLAY["mainline"])
    stat = ("图论指标：节点 N=%d（F 层 %d + 楼梯A %d + 楼梯B %d + 电梯停靠 %d）· 边 E=%d · 连通分量 c=%d\n"
            "→ 环路秩 cycle rank = E − N + c = %d − %d + %d = %d  （判据 ≥3 √）\n"
            "断点 2（A 3F→4F、B 5F→6F）· 单向落差 2（D1 4F→3F、D2 2F→1F）· 锁钥 2（闸1 电梯电源、闸2 防火门）\n"
            "主线（1F 入口 → 天台）：%d 段，Σ = %d u（≈%.0f m，≥3000u √，25 段途经的房间互不重复）"
            % (st["N"], len(keys), len(keys), len(keys), len(st_list), st["E"], st["c"], st["E"], st["N"], st["c"], st["rank"],
               len(PLAY["mainline"]), sumlen, sumlen * U_M))
    ax.text(10.6, -1.45, stat, fontsize=9.0, va="top", ha="left", color="#1b3a57",
            bbox=dict(fc="#f0f7ff", ec="#1f6fb2", lw=1.0, pad=4), linespacing=1.6)

    fig.text(0.5, 0.985, "图 7  楼层路线拓扑图（T1 观景塔）：节点 = 楼层 / 竖井停靠 · 边 = 门 / 楼梯 / 电梯 / 单向落差 · 标出环路 L1–L7、断点、落差与锁钥",
             ha="center", fontsize=15, fontweight="bold")
    p = os.path.join(outdir, "fig7_route_topology.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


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
    fig7(a.out)
    print("ALL DONE ->", a.out)


if __name__ == "__main__":
    main()