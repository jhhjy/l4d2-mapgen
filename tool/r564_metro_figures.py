# -*- coding: utf-8 -*-
r"""
R564-metro 设计图纸生成脚本（可复现：固定 seed → 同一输入 → 同一输出）
----------------------------------------------------------------------------
产出（默认写到仓库 reports/figures/）：
  fig_m1_masterplan.png   总平面图（G 层：站体投影 + 出入口 A/B + 周边道路/围墙占位）
  fig_m2_section.png       竖向剖面图（G / B1 站厅 / B2 设备夹层 / B3 站台；两组折返梯 + 三层电梯）
  fig_m3_concourse.png     B1 站厅层平面与路线（非付费回廊 / 付费区 / 闸机 / 管理用房 / 电梯厅 / 梯口 / 安全屋）
  fig_m4_platform.png      B3 站台层平面与路线（双岛站台 / 轨行区 / 废车厢 / 侧巷 / 端门 / 安全栏）
  fig_m5_mezzanine.png     B2 设备换乘夹层平面与路线（设备房间占位 / 两条换乘连廊 / 工作人员梯 / 电梯落点）
  fig_m6_topology.png      楼层路线拓扑图（图论框：N=11 / E=15 / c=1 / rank=5 / 主线 ≥3600u）

口径：1 m = 39.37 u（1 u = 2.54 cm）；玩家身高 72 u。
所有设计数值集中在 DESIGN 字典内，与 reports/r564_metro_design.md 一一对应。
颜色仅用于叙事区分（层 / 路线 / 锁钥 / 电梯），不代表真实材质。
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch, FancyBboxPatch
from matplotlib.lines import Line2D

# ---- 中文字体（Windows 自带）----
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

U_M = 0.0254  # 1u = 2.54cm
PLAYER_H = 72.0  # 玩家身高 u

# =====================================================================
# 设计数值（冻结，与 r564_metro_design.md §3 对应）
# =====================================================================
DESIGN = dict(
    # 站体投影（m）
    station_x=120.0,
    station_y=60.0,
    # 标高（u）：G 地面 / B1 站厅 / B2 夹层 / B3 站台
    z=dict(
        G=0.0,
        B1_floor=-312.0, B1_ceil=-168.0,
        B2_floor=-544.0, B2_ceil=-418.0,
        B3_rail=-768.0, B3_plat=-724.0, B3_ceil=-566.0,
    ),
    # 站台尺度（m）
    plat_len=120.0, plat_w=11.0, plat_edge=1.5,
    # 图论
    N=11, E=15, c=1, rank=5, mainline_u=3600,
)

# 分层叙事配色（仅区分，不代表材质）
LAYER_COLOR = {
    "G": "#9e9e9e",    # 地面层 灰
    "B1": "#1f6fb2",   # 站厅层 蓝
    "B2": "#6a1b9a",   # 夹层 紫
    "B3": "#2e7d32",   # 站台层 绿
}
ROUTE_MAIN = "#c62828"      # 主线 红
ROUTE_LOOP = "#e67e22"      # 回环 橙
LOCK = "#8e24aa"            # 锁钥/闸门 紫
ELEV = "#1565c0"           # 电梯 深蓝
WALL = "#37474f"            # 墙体 深灰蓝


def _box(ax, x, y, w, h, fc, ec=WALL, lw=1.2, alpha=1.0, zorder=2):
    """画一个矩形房间/区域。"""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                           linewidth=lw, alpha=alpha, zorder=zorder))


def _arrow(ax, p0, p1, color=ROUTE_MAIN, lw=1.8, ls="-", zorder=6, label=None):
    """画一条带箭头的路线。"""
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=12,
                                 color=color, lw=lw, linestyle=ls, zorder=zorder))
    if label:
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        ax.text(mx, my, label, fontsize=7.2, color=color, ha="center", va="center",
                bbox=dict(fc="white", ec=color, lw=0.5, pad=0.6), zorder=9)


# =====================================================================
# 图 1 总平面图（G 层）
# =====================================================================
def fig1(outdir):
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_aspect("equal")
    S = DESIGN
    # 站体投影轮廓（地下站在地面的投影）
    _box(ax, -S["station_x"] / 2, -S["station_y"] / 2, S["station_x"], S["station_y"],
         "#eceff1", ec=WALL, lw=1.6)
    ax.text(0, 0, "站体投影（地下三层）\nB1 站厅 / B2 夹层 / B3 双岛站台",
            ha="center", va="center", fontsize=11, color="#37474f")

    # 周边道路占位（上下两条横路）
    ax.plot([-75, 75], [38, 38], color="#b0bec5", lw=10, solid_capstyle="butt", zorder=1)
    ax.plot([-75, 75], [-38, -38], color="#b0bec5", lw=10, solid_capstyle="butt", zorder=1)
    ax.text(0, 42, "周边道路（占位）", ha="center", fontsize=8.5, color="#546e7a")
    ax.text(0, -42, "周边道路（占位）", ha="center", fontsize=8.5, color="#546e7a")

    # 出入口 A（左上）/ B（右下），雨棚 + 下行通道
    entr = [("A", -52, 12, 1), ("B", 40, -12, -1)]
    for name, x, y, _ in entr:
        _box(ax, x - 8, y - 4.5, 16, 9, "#ffe0b2", ec="#e65100", lw=1.3)
        ax.text(x, y, f"出入口 {name}\n雨棚 + 下行梯", ha="center", va="center",
                fontsize=8.2, color="#e65100")
        # 通道接入站体
        ax.plot([x, x], [y - 4 if y > 0 else y + 4, y * 0.5], color="#e65100", lw=1.4, ls="--")

    # 围墙占位（虚线框）
    ax.plot([-70, 70, 70, -70, -70], [-32, -32, 32, 32, -32],
            color="#78909c", lw=1.0, ls=":", zorder=1)

    ax.set_xlim(-78, 78); ax.set_ylim(-48, 48)
    ax.axis("off")
    ax.set_title("图 1  总平面图（G 地面层）：站体投影 + 两个出入口 + 周边道路/围墙占位",
                 fontsize=13, fontweight="bold", pad=12)
    # 图例
    leg = [
        Line2D([0], [0], marker="s", ms=11, mfc="#eceff1", mec=WALL, label="站体投影"),
        Line2D([0], [0], marker="s", ms=11, mfc="#ffe0b2", mec="#e65100", label="出入口（雨棚+梯）"),
        Line2D([0], [0], color="#b0bec5", lw=6, label="道路占位"),
        Line2D([0], [0], color="#78909c", lw=1.0, ls=":", label="围墙占位"),
    ]
    ax.legend(handles=leg, loc="lower right", fontsize=8.5, framealpha=0.95)
    p = os.path.join(outdir, "fig_m1_masterplan.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 2 竖向剖面图
# =====================================================================
def fig2(outdir):
    fig, ax = plt.subplots(figsize=(12, 7.5))
    z = DESIGN["z"]
    levels = [
        ("G 地面层", z["G"], "#eceff1"),
        ("B1 站厅层", z["B1_floor"], "#dbeafe"),
        ("B2 设备/换乘夹层", z["B2_floor"], "#f3e5f5"),
        ("B3 站台层", z["B3_plat"], "#e8f5e9"),
    ]
    # 各层楼板线 + 标签
    for name, zz, fc in levels:
        ax.plot([-30, 30], [zz, zz], color=WALL, lw=2.2, zorder=3)
        ax.text(-33, zz, f"{name}\nz={zz:.0f}u", ha="right", va="center", fontsize=9)
        ax.add_patch(Rectangle((-30, zz - 60), 60, 60, facecolor=fc, alpha=0.35, zorder=1))

    # 层高标注（右侧）
    gaps = [
        ("B1 净高 144u ≈3.66m", z["B1_ceil"], z["B1_floor"]),
        ("B2 净高 126u ≈3.20m", z["B2_ceil"], z["B2_floor"]),
        ("站台净高 158u ≈4.01m", z["B3_ceil"], z["B3_plat"]),
    ]
    for label, hi, lo in gaps:
        ax.annotate("", xy=(34, lo), xytext=(34, hi),
                    arrowprops=dict(arrowstyle="<->", color="#546e7a", lw=1.1))
        ax.text(35.5, (hi + lo) / 2, label, ha="left", va="center", fontsize=8.2, color="#546e7a")

    # 两组折返梯（左、右）：B1 → B3，锯齿折线
    for sx, tag in [(-18, "梯 1（→站台 A）"), (18, "梯 2（→站台 B）")]:
        ys = [z["B1_floor"], z["B2_floor"], z["B3_plat"]]
        xs = [sx, sx + 5, sx]
        for i in range(2):
            ax.plot([xs[i], xs[i + 1]], [ys[i], ys[i + 1]], color="#2e7d32", lw=2.4, zorder=5)
        ax.text(sx, z["B3_plat"] - 70, tag, ha="center", fontsize=8.2, color="#2e7d32")

    # 电梯井道（中）：三层停靠
    ex = 0
    ax.add_patch(Rectangle((ex - 6, z["B3_plat"]), 12, z["B1_floor"] - z["B3_plat"],
                           facecolor="#e3f2fd", edgecolor=ELEV, lw=1.6, zorder=4))
    for name, zz in [("B1", z["B1_floor"]), ("B2", z["B2_floor"]), ("B3", z["B3_plat"])]:
        ax.plot([ex - 6, ex + 6], [zz, zz], color=ELEV, lw=1.4, ls="--", zorder=5)
        ax.text(ex + 7.2, zz, f"电梯停靠 {name}", ha="left", va="center",
                fontsize=8.2, color=ELEV, zorder=6,
                bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.85))
    ax.text(ex, z["B1_floor"] - 34, "电梯", ha="center", va="center", fontsize=8.6,
            color=ELEV, zorder=6)
    ax.text(ex, z["B3_plat"] + 34, "func_elevator · 3 站", ha="center", va="center",
            fontsize=7.2, color=ELEV, zorder=6)

    # 轨床/月台高差标注
    ax.annotate("", xy=(26, z["B3_plat"]), xytext=(26, z["B3_rail"]),
                arrowprops=dict(arrowstyle="<->", color="#e65100", lw=1.1))
    ax.text(27.5, (z["B3_plat"] + z["B3_rail"]) / 2, "月台 +44u ≈1.12m\n（现状 96u 偏高，待裁定）",
            ha="left", va="center", fontsize=7.8, color="#e65100")

    ax.set_xlim(-40, 58); ax.set_ylim(z["B3_rail"] - 120, 120)
    ax.axis("off")
    ax.set_title("图 2  竖向剖面图：G / B1 站厅 / B2 夹层 / B3 站台；两组折返梯 + 一部三层电梯",
                 fontsize=13, fontweight="bold", pad=12)
    p = os.path.join(outdir, "fig_m2_section.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 3 B1 站厅层平面与路线
# =====================================================================
def fig3(outdir):
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.set_aspect("equal")
    # 外墙 120 × 36
    _box(ax, -60, -18, 120, 36, "#f5f7fa", ec=WALL, lw=1.8)
    # n3 非付费集散厅（外环）
    ax.text(-42, 12, "n3 非付费集散厅（L1 回廊）", fontsize=9.2, color=LAYER_COLOR["B1"])
    # n4 付费区
    _box(ax, -12, -12, 52, 24, "#dbeafe", ec=LAYER_COLOR["B1"], lw=1.4)
    ax.text(14, 6, "n4 付费区", ha="center", fontsize=10, color=LAYER_COLOR["B1"])
    # G1 闸机排（付费区入口）
    ax.plot([-12, -12], [-10, 10], color=LOCK, lw=3.2, zorder=5)
    ax.text(-12, 13, "G1 闸机排", ha="center", fontsize=8.2, color=LOCK)
    # n5 管理用房（左上）
    _box(ax, -58, 4, 20, 12, "#f3e5f5", ec=LOCK, lw=1.3)
    ax.text(-48, 10, "n5 管理用房\n（锁钥 D1）", ha="center", va="center", fontsize=8.4, color=LOCK)
    # 电梯厅（付费区中央）
    _box(ax, -4, -4, 10, 8, "#e3f2fd", ec=ELEV, lw=1.3)
    ax.text(1, 6.5, "电梯厅", ha="center", va="center", fontsize=8.2, color=ELEV)
    # 梯 1 / 梯 2 口
    _box(ax, 24, -18, 12, 6, "#e8f5e9", ec="#2e7d32", lw=1.2)
    ax.text(30, -15, "梯 1 → 站台 A", ha="center", va="center", fontsize=7.8, color="#2e7d32")
    _box(ax, 24, 12, 12, 6, "#e8f5e9", ec="#2e7d32", lw=1.2)
    ax.text(30, 15, "梯 2 → 站台 B", ha="center", va="center", fontsize=7.8, color="#2e7d32")
    # n11 安全屋（右端）
    _box(ax, 46, -16, 12, 32, "#ffebee", ec=ROUTE_MAIN, lw=1.4)
    ax.text(52, 0, "n11\n安全屋\n（finale）", ha="center", va="center", fontsize=8.6, color=ROUTE_MAIN)
    # 出入口 A/B 接入
    ax.text(-58, -12, "n1 出入口 A", fontsize=8.2, color="#546e7a")
    ax.text(38, -16.5, "n2 出入口 B", fontsize=8.2, color="#546e7a")

    # 主路线：A 口 → 非付费 → 闸机 → 付费 → 安全屋
    _arrow(ax, (-56, -12), (-30, -6), color=ROUTE_MAIN)
    _arrow(ax, (-30, -6), (-12, 0), color=ROUTE_MAIN, label="G1")
    _arrow(ax, (-12, 0), (46, 0), color=ROUTE_MAIN)
    # 锁钥往返 L5：付费 → 管理用房 → 夹层 → 回付费
    _arrow(ax, (-12, 6), (-38, 10), color=LOCK, ls="--", label="D1")
    ax.text(-20, 16, "L5 锁钥往返环", fontsize=8.4, color=ROUTE_LOOP)

    ax.set_xlim(-64, 64); ax.set_ylim(-22, 22)
    ax.axis("off")
    ax.set_title("图 3  B1 站厅层平面与路线：非付费回廊 / 付费区 / 闸机 / 管理用房 / 电梯厅 / 双梯口 / 安全屋",
                 fontsize=12.5, fontweight="bold", pad=10)
    p = os.path.join(outdir, "fig_m3_concourse.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 4 B3 站台层平面与路线
# =====================================================================
def fig4(outdir):
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.set_aspect("equal")
    # 轨行区（外 + 中）与双岛，y 向布置
    # 外轨 A
    _box(ax, -55, 18, 110, 8, "#263238", ec=WALL, lw=1.0)
    ax.text(0, 22, "外轨行区（线 A 外侧）", ha="center", va="center", fontsize=8, color="#eceff1")
    # 岛式站台 A
    _box(ax, -55, 7, 110, 11, "#e8f5e9", ec="#2e7d32", lw=1.5)
    ax.text(-48, 12.5, "n7 站台 A（线 A 岛式）120m × 11m", fontsize=8.8, color="#2e7d32")
    # 中间轨道（双岛共用）
    _box(ax, -55, -5, 110, 12, "#263238", ec=WALL, lw=1.0)
    # 废车厢 2–3 节（中间轨道）
    for i, cx in enumerate([-38, -19, 0]):
        _box(ax, cx, -4, 17, 10, "#8d6e63", ec="#4e342e", lw=1.2, zorder=4)
        ax.text(cx + 8.5, 1, f"废车 {i+1}", ha="center", va="center", fontsize=7.8,
                color="#fff", fontweight="bold", zorder=6)
    ax.text(48, 1, "n9 废车厢（可进入 2–3 节 · D3 单向门）", ha="right",
            fontsize=8.0, color="#ffe0b2")
    # 岛式站台 B
    _box(ax, -55, -18, 110, 11, "#e8f5e9", ec="#2e7d32", lw=1.5)
    ax.text(-48, -12.5, "n8 站台 B（线 B 岛式）120m × 11m", fontsize=8.8, color="#2e7d32")
    # 外轨 B
    _box(ax, -55, -29, 110, 8, "#263238", ec=WALL, lw=1.0)
    ax.text(0, -25, "外轨行区（线 B 外侧）", ha="center", va="center", fontsize=8, color="#eceff1")

    # 安全栏（岛边虚线）+ 黄色安全带占位
    for yy in (7, 18, -18, -7):
        ax.plot([-55, 55], [yy, yy], color="#f9a825", lw=1.6, ls="--", zorder=5)
    # 端门
    for xx in (-55, 55):
        ax.plot([xx, xx], [7, 18], color=LOCK, lw=2.4)
        ax.plot([xx, xx], [-18, -7], color=LOCK, lw=2.4)
    ax.text(50, 20.5, "端部端门", ha="right", fontsize=7.6, color=LOCK)

    # n10 区间侧巷（左端连两岛）
    _box(ax, -62, -18, 7, 36, "#fff3e0", ec=ROUTE_LOOP, lw=1.3)
    ax.text(-58.5, 0, "n10\n侧巷", ha="center", va="center", fontsize=7.8, color=ROUTE_LOOP)

    # 路线：A 岛 → 车厢 → 侧巷 → B 岛（L4）
    _arrow(ax, (-30, 12.5), (-30, 6), color=ROUTE_MAIN)
    _arrow(ax, (-10, 1), (-10, -12.5), color=ROUTE_MAIN)
    _arrow(ax, (-52, -12.5), (-58, -6), color=ROUTE_LOOP, label="侧巷")
    _arrow(ax, (-58, 6), (-52, 12.5), color=ROUTE_LOOP)
    ax.text(20, -14.5, "L4 车厢—侧巷环：A 岛 → 废车 → 侧巷 → B 岛", fontsize=8.4, color=ROUTE_LOOP)

    ax.set_xlim(-66, 60); ax.set_ylim(-33, 26)
    ax.axis("off")
    ax.set_title("图 4  B3 站台层平面与路线：双岛站台 + 轨行区 + 废车厢 + 侧巷 + 端门 + 安全栏",
                 fontsize=12.5, fontweight="bold", pad=10)
    p = os.path.join(outdir, "fig_m4_platform.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 5 B2 设备/换乘夹层平面与路线
# =====================================================================
def fig5(outdir):
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.set_aspect("equal")
    # 外环走廊 120 × 30
    _box(ax, -60, -15, 120, 30, "#f5f0f7", ec=WALL, lw=1.6)
    # 设备房间占位（中部 3 间一排 + 顶廊 1 间，四周留走廊环）
    rooms = [(-42, -5, 22, 10, "环控机房"), (-12, -5, 22, 10, "变电/配电"),
             (18, -5, 22, 10, "信号/通信"), (-42, 6, 22, 6, "气瓶/备品")]
    for x, y, w, h, name in rooms:
        _box(ax, x, y, w, h, "#e1bee7", ec=LOCK, lw=1.1)
        ax.text(x + w / 2, y + h / 2, name, ha="center", va="center", fontsize=8.0, color=LOCK)
    # 两条换乘连廊（上 → A，下 → B）
    _box(ax, 30, 10, 20, 5, "#e8f5e9", ec="#2e7d32", lw=1.2)
    ax.text(40, 12.5, "换乘连廊 → 站台 A", ha="center", va="center", fontsize=7.8, color="#2e7d32")
    _box(ax, 30, -15, 20, 5, "#e8f5e9", ec="#2e7d32", lw=1.2)
    ax.text(40, -12.5, "换乘连廊 → 站台 B", ha="center", va="center", fontsize=7.8, color="#2e7d32")
    # 工作人员梯（左，接 B1 管理用房）
    _box(ax, -58, -5, 12, 10, "#fff3e0", ec=ROUTE_LOOP, lw=1.2)
    ax.text(-52, 0, "工作人员梯\nD2 → n5", ha="center", va="center", fontsize=7.6, color=ROUTE_LOOP)
    # 电梯落点（底廊中央，不压设备房间）
    _box(ax, -6, -13, 12, 5, "#e3f2fd", ec=ELEV, lw=1.3)
    ax.text(0, -10.5, "电梯落点", ha="center", va="center", fontsize=8.0, color=ELEV)

    # L3 换乘环：A 连廊 → 走廊环 → B 连廊
    _arrow(ax, (30, 12.5), (-30, 12.5), color=ROUTE_LOOP, ls="--")
    _arrow(ax, (-30, -12.5), (30, -12.5), color=ROUTE_LOOP, ls="--")
    ax.text(-30, 16, "L3 夹层换乘环：两站台经连廊 + 走廊环往返", fontsize=8.4, color=ROUTE_LOOP)

    ax.set_xlim(-64, 64); ax.set_ylim(-19, 19)
    ax.axis("off")
    ax.set_title("图 5  B2 设备/换乘夹层平面与路线：设备房间占位 + 两条换乘连廊 + 工作人员梯 + 电梯落点",
                 fontsize=12.5, fontweight="bold", pad=10)
    p = os.path.join(outdir, "fig_m5_mezzanine.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


# =====================================================================
# 图 6 路线拓扑图
# =====================================================================
def fig6(outdir):
    fig, ax = plt.subplots(figsize=(12, 8))
    # 节点坐标（按层分区）
    nodes = {
        "n1": (-7, 3.2, "G", "出入口 A"),
        "n2": (7, 3.2, "G", "出入口 B"),
        "n3": (-4, 1.3, "B1", "非付费集散厅"),
        "n4": (0, 0.2, "B1", "付费区"),
        "n5": (-6.5, -1.4, "B1", "管理用房"),
        "n11": (6.5, 0.8, "B1", "安全屋"),
        "n6": (0, -2.4, "B2", "设备换乘夹层"),
        "n7": (-3.5, -3.8, "B3", "站台 A"),
        "n8": (3.5, -3.8, "B3", "站台 B"),
        "n9": (-4.8, -5.3, "B3", "废车厢"),
        "n10": (0, -5.3, "B3", "区间侧巷"),
    }
    # 边清单（与设计文档 §4 一致）
    edges = [
        ("n1", "n3", "入口"), ("n2", "n3", "入口"),
        ("n3", "n4", "G1 闸机"), ("n4", "n5", "D1 锁钥"),
        ("n4", "n7", "梯 1"), ("n4", "n8", "梯 2"),
        ("n4", "n6", "电梯"), ("n6", "n7", "连廊"), ("n6", "n8", "连廊"),
        ("n7", "n9", "车厢"), ("n9", "n10", "车厢→侧巷"), ("n8", "n10", "侧巷"),
        ("n5", "n6", "D2 锁钥"), ("n7", "n8", "换乘通道"), ("n4", "n11", "收尾"),
    ]
    # 画边
    for a, b, tag in edges:
        x0, y0 = nodes[a][:2]; x1, y1 = nodes[b][:2]
        color = LOCK if "锁钥" in tag else (ELEV if tag == "电梯" else "#546e7a")
        ls = "--" if "锁钥" in tag else "-"
        ax.plot([x0, x1], [y0, y1], color=color, lw=1.5, ls=ls, zorder=2)
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, tag, fontsize=6.8, color=color,
                ha="center", va="center", bbox=dict(fc="white", ec=color, lw=0.4, pad=0.4), zorder=3)
    # 画节点
    for name, (x, y, layer, label) in nodes.items():
        ax.add_patch(Circle((x, y), 0.55, facecolor=LAYER_COLOR[layer],
                            edgecolor=WALL, lw=1.4, zorder=5))
        ax.text(x, y, name, ha="center", va="center", fontsize=8.4, color="white",
                fontweight="bold", zorder=6)
        ax.text(x, y - 0.85, label, ha="center", va="center", fontsize=7.6, color="#263238")

    # 图论指标框
    stat = ("图论指标：节点 N=%d · 边 E=%d · 连通分量 c=%d\n"
            "→ 环路秩 cycle rank = E − N + c = %d − %d + %d = %d（判据 ≥3 √）\n"
            "主线（入口 A → 站厅 → 站台/车厢/侧巷 → 安全屋）：≥%d u（≈%.0f m）\n"
            "回环：L1 站厅回廊 · L2 双通道 · L3 夹层换乘 · L4 车厢侧巷 · L5 锁钥往返"
            % (DESIGN["N"], DESIGN["E"], DESIGN["c"], DESIGN["E"], DESIGN["N"], DESIGN["c"],
               DESIGN["rank"], DESIGN["mainline_u"], DESIGN["mainline_u"] * U_M))
    ax.text(-8.6, -6.6, stat, fontsize=9.2, va="top", ha="left", color="#1b3a57",
            bbox=dict(fc="#f0f7ff", ec=ELEV, lw=1.0, pad=5), linespacing=1.6)

    # 图例（分层配色）
    leg = [Line2D([0], [0], marker="o", ms=11, mfc=c, mec=WALL, label=l)
           for l, c in LAYER_COLOR.items()]
    ax.legend(handles=leg, loc="upper right", fontsize=8.5, title="节点分层")

    ax.set_xlim(-9, 9); ax.set_ylim(-7.5, 4.5)
    ax.axis("off")
    ax.set_title("图 6  楼层路线拓扑图：节点 = 可走区域 · 边 = 闸机/锁钥/梯/电梯/连廊/通道",
                 fontsize=12.5, fontweight="bold", pad=10)
    p = os.path.join(outdir, "fig_m6_topology.png")
    fig.savefig(p, dpi=125); plt.close(fig)
    print("saved", p)


def main():
    ap = argparse.ArgumentParser(description="R564-metro 设计图纸生成")
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "figures"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    fig1(a.out)
    fig2(a.out)
    fig3(a.out)
    fig4(a.out)
    fig5(a.out)
    fig6(a.out)
    print("ALL DONE ->", a.out)


if __name__ == "__main__":
    main()
