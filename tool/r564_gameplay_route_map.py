# -*- coding: utf-8 -*-
r"""
R564-city 图 8 · 玩法路线图（T1 观景塔 1F 大堂 → 天台俯瞰终局）
----------------------------------------------------------------
从 r564_city_figures.py 的 PLAY 数据读取：
  - PLAY["mainline"]  主线 25 段（段长 u）
  - PLAY["floors"]    8 层主题 + 房间
  - PLAY["elev_stops"] / stairsA / stairsB / drops / locks / loops
输出：reports/figures/fig8_gameplay_route_map.png

图面分两栏：
  左栏：T1 竖向剖切示意 + 主线 25 段编号折线（橙）+ 三条竖井（楼梯A/B 绿、电梯 蓝）
        + 断点（红叉）、单向落差（红虚线箭头）、锁钥/门禁卡（紫框）、终局俯瞰点（★）
  右栏：主线 25 段明细表（按 6 个玩法阶段分组，含段长与累计里程）+ 支线/备选/锁钥说明
"""
import os, sys, math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch, Circle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import r564_city_figures as base   # 复用 PLAY / U_M 与中文字体设置

PLAY = base.PLAY
U_M = base.U_M

# ---------------------------------------------------------------------
# 版面坐标（左栏：x 0..10.6 / y -1.5..11.0；所有楼层竖向做示意压缩）
# ---------------------------------------------------------------------
# 楼层竖向带：1F 挑高 1.55；2F–8F 各 0.86；塔身段（9F–15F）压缩为 1.70；天台 1.18
FLOORS_Y = {
    "1F": (0.00, 1.55),
    "2F": (1.55, 2.41),
    "3F": (2.41, 3.27),
    "4F": (3.27, 4.13),
    "5F": (4.13, 4.99),
    "6F": (4.99, 5.85),
    "7F": (5.85, 6.71),
    "8F": (6.71, 7.57),
    "RF": (9.27, 10.45),
}
GAP_Y = (7.57, 9.27)          # 9F–15F 上部塔身（不开放）
Z_LABEL = {                    # 图面标注用真实标高
    "1F": "z 0–288u（挑高 2 层）", "2F": "z 288–432u", "3F": "z 432–576u",
    "4F": "z 576–720u", "5F": "z 720–864u", "6F": "z 864–1008u",
    "7F": "z 1008–1152u", "8F": "z 1152–1296u", "RF": "z 2220u",
}
MID = {k: (v[0] + v[1]) / 2.0 for k, v in FLOORS_Y.items()}

X_L, X_R = 0.35, 8.35         # 楼层带左右边界
X_SB, X_EL, X_SA = 2.50, 4.50, 6.50   # 楼梯 B / 电梯 / 楼梯 A 三条竖井
X_CALL = 8.55                 # 右侧批注列起始 x

THEME_SHORT = {f["key"]: f["theme"] for f in PLAY["floors"]}
THEME_SHORT["RF"] = "天台 · 观景 / 终局"
FCOL = {f["key"]: f["col"] for f in PLAY["floors"]}
FCOL["RF"] = "#e8f5e9"

# ---------------------------------------------------------------------
# 主线 25 段：每段折线坐标（示意）+ 样式
#   实线=正常推进；虚线=退回绕行；竖段坐标落在楼梯竖井 x 上
# ---------------------------------------------------------------------
STEPS = {
    1:  [(4.50, 0.28), (3.20, 0.44), (3.20, 0.80), (4.50, 0.80)],
    2:  [(4.50, 0.80), (4.50, 1.12), (2.50, 1.12)],
    3:  [(2.50, 1.12), (2.50, 2.12)],
    4:  [(2.50, 2.12), (3.15, 1.78), (3.70, 2.22), (4.25, 1.78), (4.80, 2.22), (5.35, 1.78), (5.90, 2.12)],
    5:  [(5.90, 2.12), (6.50, 2.12)],
    6:  [(6.50, 2.12), (6.50, 2.95)],
    7:  [(6.50, 2.95), (5.70, 2.68), (4.90, 2.98), (4.10, 2.68), (3.30, 2.96), (2.72, 2.78)],
    8:  [(2.72, 2.78), (2.50, 2.78)],
    9:  [(2.50, 2.78), (2.50, 3.86)],
    10: [(2.50, 3.86), (3.30, 3.55), (4.10, 3.92), (4.90, 3.58), (5.50, 3.82)],
    11: [(5.50, 3.82), (5.90, 3.58), (6.18, 3.74)],
    12: [(6.18, 3.74), (6.50, 3.74)],
    13: [(6.50, 3.74), (6.50, 4.66)],
    14: [(6.50, 4.66), (5.60, 4.38), (4.70, 4.70), (3.80, 4.38), (2.92, 4.62), (2.56, 4.55)],
    15: [(2.56, 4.55), (2.50, 4.55), (2.50, 4.92)],
    16: [(2.50, 4.92), (2.50, 4.27), (4.50, 4.22), (6.50, 4.27), (6.50, 4.66)],
    17: [(6.50, 4.66), (6.50, 5.56)],
    18: [(6.50, 5.56), (5.70, 5.28), (4.90, 5.60), (4.10, 5.28), (3.30, 5.58), (2.86, 5.42)],
    19: [(2.86, 5.42), (2.86, 5.08), (4.50, 5.02), (6.50, 5.12)],
    20: [(6.50, 5.12), (6.50, 6.12)],
    21: [(6.50, 6.12), (5.60, 6.45), (4.70, 6.12), (3.80, 6.45), (2.56, 6.15)],
    22: [(2.56, 6.15), (2.50, 6.15), (2.50, 7.22)],
    23: [(2.50, 7.22), (3.30, 6.96), (4.10, 7.30), (4.90, 6.98), (5.70, 7.28), (6.50, 7.10)],
    24: [(6.50, 7.10), (6.50, 9.72)],
    25: [(6.50, 9.72), (5.60, 9.98), (4.60, 9.72), (3.72, 9.95), (3.30, 9.86)],
}
DASH_STEPS = {16}              # 退回绕行段用虚线

# 玩法阶段分组（步号闭区间）
STAGES = [
    ("阶段 ①  进入大堂（1F）", 1, 2, "#f3e2c7"),
    ("阶段 ②  格子间迷宫（2F）", 3, 6, "#dff0ff"),
    ("阶段 ③  门禁卡与闸2（3F–4F）", 7, 12, "#e6f0e6"),
    ("阶段 ④  起火绕行与设备层（5F–6F）", 13, 19, "#eaf7e9"),
    ("阶段 ⑤  换乘层到塔冠（7F–8F）", 20, 23, "#f6f0d9"),
    ("阶段 ⑥  天台终局（RF）", 24, 25, "#e8f5e9"),
]
STAGE_COLOR = {}
for _name, _a, _b, _c in STAGES:
    for _i in range(_a, _b + 1):
        STAGE_COLOR[_i] = _c


def polyline_mid(pts, frac=0.5):
    """返回折线上按弧长比例 frac 处的点（用于放步号圆标）。"""
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        d = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        segs.append((pts[i], pts[i + 1], d))
        total += d
    target = total * frac
    acc = 0.0
    for a, b, d in segs:
        if d <= 1e-9:
            continue
        if acc + d >= target:
            t = (target - acc) / d
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        acc += d
    return pts[-1]


def draw_left(ax):
    """左栏：楼层带 + 竖井 + 主线折线 + 事件标注。"""
    # ---- 楼层带 ----
    for k, (y0, y1) in FLOORS_Y.items():
        ax.add_patch(Rectangle((X_L, y0), X_R - X_L, y1 - y0, facecolor=FCOL[k],
                               edgecolor="#8899aa", lw=1.0, zorder=1))
        ax.text(0.48, (y0 + y1) / 2 + 0.16, k, fontsize=12.5, fontweight="bold",
                va="center", ha="left", zorder=6)
        ax.text(0.48, (y0 + y1) / 2 - 0.17, THEME_SHORT[k], fontsize=7.6,
                va="center", ha="left", color="#334", zorder=6)
        ax.text(X_R - 0.08, (y0 + y1) / 2, Z_LABEL[k], fontsize=7.2,
                va="center", ha="right", color="#607d8b", zorder=6)
    # 塔身段（压缩）
    ax.add_patch(Rectangle((X_L, GAP_Y[0]), X_R - X_L, GAP_Y[1] - GAP_Y[0],
                           facecolor="#f2f4f6", edgecolor="#b0bec5", lw=0.9,
                           hatch="///", zorder=1))
    ax.text((X_L + X_R) / 2, (GAP_Y[0] + GAP_Y[1]) / 2 + 0.18,
            "9F–15F 上部塔身（不开放）· z 1296–2220u（924u）",
            fontsize=8.4, ha="center", va="center", color="#546e7a", zorder=6)
    ax.text((X_L + X_R) / 2, (GAP_Y[0] + GAP_Y[1]) / 2 - 0.20,
            "竖向示意：本段高度压缩，非等比；楼梯 A/B 续行 + 电梯直通",
            fontsize=7.4, ha="center", va="center", color="#78909c", zorder=6)
    # 楼层名称右侧竖排标高线
    ax.text(0.52, 10.78, "T1 观景塔竖向剖切（示意）", fontsize=11.5, fontweight="bold",
            color="#1b3a57", ha="left", va="center")

    # ---- 竖井：楼梯 B / 楼梯 A（绿线；断点段红虚线 ×）----
    for name, x, blk, why in (
            ("剪刀楼梯 B", X_SB, ("5F", "6F"), "5F→6F 起火 ×"),
            ("剪刀楼梯 A", X_SA, ("3F", "4F"), "3F→4F 塌落物堵死 ×")):
        ax.plot([x, x], [1.12, 9.72], color="#2e7d32", lw=2.2, zorder=3, solid_capstyle="round")
        y_a0, y_b0 = FLOORS_Y[blk[0]][1], FLOORS_Y[blk[1]][0]
        ax.plot([x, x], [y_a0 + 0.02, y_b0 - 0.02], color="#c62828", lw=3.2,
                ls=(0, (3, 2)), zorder=9)
        ax.text(x, (y_a0 + y_b0) / 2, "×", color="#c62828", fontsize=19,
                fontweight="bold", ha="center", va="center", zorder=11,
                bbox=dict(fc="#fff1f0", ec="none", pad=0.2))
        ax.text(x, 10.80, name, fontsize=8.6, fontweight="bold", color="#1b5e20",
                ha="center", va="center", zorder=7)
        # 断点小标签（贴在竖井右侧，避免压主线）
        off = 0.12 if x == X_SB else -0.12
        ha = "left" if x == X_SB else "right"
        ax.text(x + off, (y_a0 + y_b0) / 2 + 0.02, why, fontsize=6.9, color="#b71c1c",
                ha=ha, va="center", zorder=12,
                bbox=dict(fc="#fff1f0", ec="#c62828", lw=0.5, pad=1.0))

    # ---- 电梯竖井（蓝线 + 6 停靠）----
    ax.plot([X_EL, X_EL], [0.80, 9.86], color="#1f6fb2", lw=2.6, zorder=3, solid_capstyle="round")
    for k in PLAY["elev_stops"]:
        ax.plot(X_EL, MID[k], marker="o", ms=9, mfc="#9fd0f5", mec="#1f6fb2", mew=1.8, zorder=7)
    for k in ("2F", "5F", "7F"):
        ax.plot(X_EL, MID[k], marker="x", ms=8, color="#90a4ae", zorder=7)
        ax.text(X_EL + 0.10, MID[k] - 0.12, "不停", fontsize=6.6, color="#78909c",
                ha="left", va="top", zorder=7)
    ax.text(X_EL, 10.80, "电梯（客梯2）", fontsize=8.6, fontweight="bold", color="#0d47a1",
            ha="center", va="center", zorder=7)
    ax.text(X_EL, 10.62, "停靠：1F/3F/4F/6F/8F/天台", fontsize=6.6, color="#1565c0",
            ha="center", va="center", zorder=7)

    # ---- 主线 25 段折线 ----
    for n in range(1, 26):
        pts = STEPS[n]
        dash = n in DASH_STEPS
        col = "#e65100" if not dash else "#ef6c00"
        ls = (0, (4, 2)) if dash else "-"
        # 白色描边垫底，保证压过竖井线也看得清
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        ax.plot(xs, ys, color="white", lw=6.2, ls=ls, solid_capstyle="round",
                solid_joinstyle="round", zorder=4)
        ax.plot(xs, ys, color=col, lw=3.4, ls=ls, solid_capstyle="round",
                solid_joinstyle="round", zorder=5)
        # 段末箭头（沿最后一段方向）
        a, b = pts[-2], pts[-1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L > 1e-6:
            ux, uy = dx / L, dy / L
            sx, sy = b[0] - ux * 0.02, b[1] - uy * 0.02
            ex, ey = b[0] + ux * 0.10, b[1] + uy * 0.10
            ax.annotate("", xy=(ex, ey), xytext=(sx, sy),
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=2.0,
                                        mutation_scale=11, shrinkA=0, shrinkB=0), zorder=6)
        # 步号圆标
        mx, my = polyline_mid(pts, 0.5)
        if n == 7:   # 3F 波浪段中点偏左，避开 门禁卡
            mx, my = 4.10, 2.94
        if n == 25:  # 避开电梯天台停靠节点
            mx, my = 5.62, 10.06
        ax.plot(mx, my, marker="o", ms=15.5, mfc="#ffffff", mec=col, mew=1.8, zorder=12)
        ax.text(mx, my, str(n), fontsize=6.2, fontweight="bold", color="#bf360c",
                ha="center", va="center", zorder=13)

    # ---- 单向落差 D1 / D2（右侧红虚线弧箭头）----
    for code, a, b, txt in PLAY["drops"]:
        x = 8.02
        ya, yb = MID[a], MID[b]
        ax.annotate("", xy=(x, yb + 0.10), xytext=(x, ya - 0.10),
                    arrowprops=dict(arrowstyle="-|>", color="#d84315", lw=2.2, ls="--",
                                    connectionstyle="arc3,rad=0.45", mutation_scale=12), zorder=8)
    # ---- 终局星标 ----
    ax.plot(3.30, 9.86, marker="*", ms=19, mfc="#ffca28", mec="#e65100", mew=1.2, zorder=14)
    ax.text(3.30, 9.56, "终局 · 观景平台 360° 俯瞰", fontsize=7.8, fontweight="bold",
            color="#bf360c", ha="center", va="top", zorder=14,
            bbox=dict(fc="#fff8e1", ec="#e65100", lw=0.6, pad=1.2))
    # 起点标记
    ax.plot(4.50, 0.28, marker="^", ms=10, mfc="#e65100", mec="white", mew=1.0, zorder=14)
    ax.text(4.66, 0.26, "起点 · 1F 正门厅", fontsize=7.6, fontweight="bold",
            color="#bf360c", ha="left", va="center", zorder=14)

    # ---- 右侧批注列（事件 / 锁钥 / 断点）----
    def callout(y, text, fc, ec, tc, weight="bold"):
        ax.text(X_CALL, y, text, fontsize=7.6, color=tc, ha="left", va="center",
                fontweight=weight, zorder=15,
                bbox=dict(fc=fc, ec=ec, lw=0.8, boxstyle="round,pad=0.30"))

    callout(MID["1F"], "入口层：电梯断电，试按无反应\n先走楼梯 B 上 2F", "#fff3e0", "#e65100", "#bf360c", "normal")
    callout(MID["3F"], "★ 门禁卡（3F 老板间）\n可开 6F→7F 防火门", "#f3e5f5", "#8e24aa", "#6a1b9a")
    callout(MID["4F"] + 0.16, "闸2（4F 监控室）\n→ 释放 6F→7F 防火门", "#f3e5f5", "#8e24aa", "#6a1b9a")
    callout(MID["4F"] - 0.24, "D1 塌楼板 ↓ 3F（单向 −144u）\n+ 4F 档案库房窄巷", "#fff8e1", "#e65100", "#bf360c", "normal")
    callout(MID["5F"], "楼梯 B 5F→6F 起火 ×\n退回走环廊，改楼梯 A", "#fff1f0", "#c62828", "#b71c1c", "normal")
    callout(MID["6F"] + 0.20, "闸1（6F 配电室）→ 电梯通电", "#f3e5f5", "#8e24aa", "#6a1b9a")
    callout(MID["6F"] - 0.22, "防火门 6F→7F（闸2 / 门禁卡）", "#f3e5f5", "#8e24aa", "#6a1b9a")
    callout(MID["7F"], "7F 换乘层：电梯不停\n空中大堂 → 观景区 → 楼梯 B", "#f6f0d9", "#f9a825", "#795548", "normal")
    callout(MID["8F"], "8F 观景前厅 → 楼梯 A\n上 924u（58 级）到天台", "#e8f4fb", "#1f6fb2", "#0d47a1", "normal")
    callout(MID["RF"], "天台：观景平台 · 俯瞰点（终局）\n电梯机房/水箱/冷却塔/楼梯顶间", "#e8f5e9", "#2e7d32", "#1b5e20")
    callout(MID["2F"], "D2 地板塌陷 ↓ 1F（单向 −144u）\n2F 格子间迷宫 A→B→C→D", "#fff8e1", "#e65100", "#bf360c", "normal")

    # 引线：批注 → 对应楼层带右边缘
    for y, y2 in [(MID["1F"], MID["1F"]), (MID["3F"], MID["3F"]), (MID["4F"] + 0.16, MID["4F"] + 0.16),
                  (MID["4F"] - 0.24, MID["4F"] - 0.24), (MID["5F"], MID["5F"]), (MID["6F"] + 0.20, MID["6F"] + 0.20),
                  (MID["6F"] - 0.22, MID["6F"] - 0.22), (MID["7F"], MID["7F"]), (MID["8F"], MID["8F"]),
                  (MID["RF"], MID["RF"]), (MID["2F"], MID["2F"])]:
        ax.plot([X_R + 0.01, X_CALL - 0.02], [y2, y], color="#90a4ae", lw=0.6, ls=":", zorder=2)

    # ---- 底部图例 ----
    ly = -0.55
    items = [
        ("line", "#e65100", "-", "主线推进（25 段，带箭头）"),
        ("line", "#ef6c00", (0, (4, 2)), "退回 / 环廊绕行"),
        ("line", "#2e7d32", "-", "剪刀楼梯 A / B"),
        ("line", "#1f6fb2", "-", "电梯竖井（6 停靠）"),
        ("line", "#c62828", (0, (3, 2)), "断点 ×（不可通）"),
        ("box", "#f3e5f5", "#8e24aa", "锁钥 / 门禁卡"),
        ("dash", "#d84315", (0, (3, 2)), "单向落差 D1 / D2"),
        ("star", "#ffca28", "#e65100", "终局俯瞰点"),
    ]
    lx = 0.45
    for kind, a, b, label in items:
        if kind == "line":
            ax.plot([lx, lx + 0.45], [ly, ly], color=a, lw=2.6, ls=b, zorder=10)
            ax.text(lx + 0.52, ly, label, fontsize=7.3, va="center", color="#333")
            lx += 0.52 + len(label) * 0.128 + 0.28
        elif kind == "dash":
            ax.plot([lx, lx + 0.45], [ly, ly], color=a, lw=2.2, ls=b, zorder=10)
            ax.plot(lx + 0.22, ly, marker=">", ms=5, color=a)
            ax.text(lx + 0.52, ly, label, fontsize=7.3, va="center", color="#333")
            lx += 0.52 + len(label) * 0.128 + 0.28
        elif kind == "box":
            ax.text(lx + 0.28, ly, "锁钥", fontsize=6.8, color="#6a1b9a", ha="center", va="center",
                    bbox=dict(fc=a, ec=b, lw=0.8, pad=1.0), zorder=10)
            ax.text(lx + 0.62, ly, label, fontsize=7.3, va="center", color="#333")
            lx += 0.62 + len(label) * 0.128 + 0.28
        elif kind == "star":
            ax.plot(lx + 0.10, ly, marker="*", ms=13, mfc=a, mec=b, zorder=10)
            ax.text(lx + 0.28, ly, label, fontsize=7.3, va="center", color="#333")
            lx += 0.28 + len(label) * 0.128 + 0.15

    # 第二条图例：主数值
    ax.text(0.45, -1.05,
            "主线 25 段 · Σ 15,508u（≈394m）· 60 个可进房间/空间 + 天台 5 处 · 可绕环路 7 条（cycle rank = 13）· 断点 2 · 单向落差 2 · 锁钥 2 闸 + 1 卡 · 电梯 6 停靠",
            fontsize=8.4, color="#1b3a57", ha="left", va="center", fontweight="bold")

    ax.set_xlim(0, 10.75)
    ax.set_ylim(-1.35, 11.0)
    ax.axis("off")


def draw_right(ax2):
    """右栏：主线 25 段明细表（按玩法阶段分组）+ 支线/备选/锁钥说明。"""
    mainline = PLAY["mainline"]
    total = sum(x[1] for x in mainline)
    # 累计
    cum = []
    acc = 0.0
    for _, L in mainline:
        acc += L
        cum.append(acc)

    y = 0.985
    ax2.text(0.0, y, "主线 25 段明细（1F 入口 → 天台终局）", fontsize=12.2, fontweight="bold",
             color="#1b3a57", ha="left", va="top")
    y -= 0.036
    ax2.text(0.0, y, "按 6 个玩法阶段分组 · 段长单位 u（1u = 2.54cm）· 累计里程 m", fontsize=7.8,
             color="#607d8b", ha="left", va="top")
    y -= 0.030

    # 表头
    hdr_y = y
    ax2.add_patch(Rectangle((0.0, hdr_y - 0.024), 1.0, 0.026, facecolor="#1b3a57",
                            edgecolor="none", transform=ax2.transAxes, clip_on=False))
    ax2.text(0.022, hdr_y - 0.011, "#", fontsize=7.8, color="white", fontweight="bold", va="center")
    ax2.text(0.075, hdr_y - 0.011, "所在层 / 方式", fontsize=7.8, color="white", fontweight="bold", va="center")
    ax2.text(0.225, hdr_y - 0.011, "主线动作", fontsize=7.8, color="white", fontweight="bold", va="center")
    ax2.text(0.805, hdr_y - 0.011, "段长 u", fontsize=7.8, color="white", fontweight="bold", va="center", ha="right")
    ax2.text(0.905, hdr_y - 0.011, "累计 m", fontsize=7.8, color="white", fontweight="bold", va="center", ha="right")
    ax2.text(0.985, hdr_y - 0.011, "占比", fontsize=7.8, color="white", fontweight="bold", va="center", ha="right")
    y = hdr_y - 0.030

    ROW_H = 0.0200
    STG_H = 0.0232

    def split_step(txt):
        """把 '1F 门厅 → 大堂 ...' 拆成 所在层/方式 与 动作。"""
        prefixes = ["1F ", "2F ", "3F ", "4F ", "5F ", "6F ", "7F ", "8F ", "天台 ",
                    "楼梯 A：", "楼梯 B："]
        for p in prefixes:
            if txt.startswith(p):
                return p.strip(" ："), txt[len(p):]
        return "", txt

    n = 0
    for st_name, a, b, col in STAGES:
        # 阶段条
        ax2.add_patch(Rectangle((0.0, y - STG_H + 0.004), 1.0, STG_H - 0.004, facecolor=col,
                                edgecolor="#b0bec5", lw=0.5, clip_on=False))
        ax2.text(0.012, y - STG_H / 2 + 0.002, st_name, fontsize=8.0, fontweight="bold",
                 color="#263238", va="center")
        y -= STG_H
        for i in range(a, b + 1):
            txt, L = mainline[i - 1]
            loc, act = split_step(txt)
            bg = "#ffffff" if (i % 2 == 1) else "#f6f8fa"
            ax2.add_patch(Rectangle((0.0, y - ROW_H), 1.0, ROW_H, facecolor=bg,
                                    edgecolor="none", clip_on=False))
            # 步号（同左栏步号）
            ax2.text(0.022, y - ROW_H / 2, str(i), fontsize=7.4, fontweight="bold",
                     color="#bf360c", va="center", ha="left")
            ax2.text(0.075, y - ROW_H / 2, loc, fontsize=7.1, color="#455a64", va="center", ha="left")
            ax2.text(0.225, y - ROW_H / 2, act, fontsize=7.2, color="#212121", va="center", ha="left")
            ax2.text(0.805, y - ROW_H / 2, "{:,}".format(L), fontsize=7.1, color="#212121",
                     va="center", ha="right")
            ax2.text(0.905, y - ROW_H / 2, "{:.1f}".format(cum[i - 1] * U_M), fontsize=7.1,
                     color="#212121", va="center", ha="right")
            ax2.text(0.985, y - ROW_H / 2, "{:.1f}%".format(cum[i - 1] / total * 100.0),
                     fontsize=7.1, color="#607d8b", va="center", ha="right")
            y -= ROW_H
            n += 1
    # 合计行
    ax2.add_patch(Rectangle((0.0, y - 0.028), 1.0, 0.028, facecolor="#fff3e0",
                            edgecolor="#e65100", lw=0.6, clip_on=False))
    ax2.text(0.022, y - 0.014, "Σ", fontsize=8.0, fontweight="bold", color="#bf360c", va="center")
    ax2.text(0.075, y - 0.014, "25 段", fontsize=7.6, fontweight="bold", color="#bf360c", va="center")
    ax2.text(0.225, y - 0.014, "主线总长 = %.0f u ≈ %.1f m（判据 ≥3000u √；25 段途经房间互不重复）" % (total, total * U_M),
             fontsize=7.4, fontweight="bold", color="#bf360c", va="center")
    ax2.text(0.805, y - 0.014, "{:,}".format(int(total)), fontsize=7.4, fontweight="bold",
             color="#bf360c", va="center", ha="right")
    ax2.text(0.905, y - 0.014, "{:.1f}".format(total * U_M), fontsize=7.4, fontweight="bold",
             color="#bf360c", va="center", ha="right")
    ax2.text(0.985, y - 0.014, "100%", fontsize=7.4, fontweight="bold", color="#bf360c",
             va="center", ha="right")
    y -= 0.044

    # ---- 底部：支线 / 备选 / 锁钥 说明 ----
    notes = [
        ("电梯快速线（需闸1 合闸）", "6 停靠：1F / 3F / 4F / 6F / 8F / 天台；2F、5F、7F 不停。6F 配电室合闸后呼梯按钮 Enable，可直达 8F 或天台，跳过逐层爬楼。"),
        ("双锁钥（互为保底）", "闸1 = 6F 配电室 → 电梯通电；6F→7F 防火门可由 闸2（4F 监控室电磁释放）或 门禁卡（3F 老板间）任一路解锁，不卡死。"),
        ("单向落差（只下不上）", "D1：4F 服务器机房 1 东北角塌楼板 96×96 洞口 → 落 3F 大会议室（−144u）；D2：2F 格子间 C 西南角地板塌陷 → 落 1F 休息区（−144u）。"),
        ("断点绕行", "楼梯 A：3F→4F 被塌落物堵死 → 改走楼梯 B；楼梯 B：5F→6F 起火 → 退回环廊改走楼梯 A。两条楼梯互为绕行，联合仍连通 1F→天台。"),
        ("可绕环路（7 条，cycle rank=13）", "L1 1F–2F · L2 2F–3F · L3 4F–5F · L4 6F–7F · L5 4F 塌楼板↓3F + 楼梯B↑4F · L6 电梯+楼梯 1F→3F→楼梯A↓2F→楼梯B↓1F · L7 每层环廊一圈（9 条）。"),
        ("支线 / 备选竖线", "剪刀楼梯 A、B 均 1F→天台（每层 9 级×32u；8F→天台 924u = 58 级×16u）；8F→天台另有静态维保楼梯（北外环带三跑，nav 洪泛/备用通道）。"),
    ]
    # 底部说明放入 2 列 3 行小框
    box_w = 0.495
    box_h = 0.052
    gap = 0.008
    start_y = 0.012 + 3 * (box_h + gap) - gap  # 顶部
    for idx, (title, body) in enumerate(notes):
        col_i = idx % 2
        row_i = idx // 2
        bx = col_i * (box_w + 0.010)
        by = start_y - (row_i + 1) * box_h - row_i * gap
        ax2.add_patch(FancyBboxPatch((bx + 0.004, by), box_w - 0.008, box_h,
                                     boxstyle="round,pad=0.002,rounding_size=0.008",
                                     facecolor="#f7fafc", edgecolor="#b0bec5", lw=0.7,
                                     transform=ax2.transAxes, clip_on=False))
        ax2.text(bx + 0.016, by + box_h - 0.011, title, fontsize=7.8, fontweight="bold",
                 color="#1b3a57", va="top")
        # 正文按宽度折行（约 44 个全角字符/行）
        line = ""
        lines = []
        for ch in body:
            line += ch
            if len(line) >= 52:
                lines.append(line)
                line = ""
        if line:
            lines.append(line)
        ax2.text(bx + 0.016, by + box_h - 0.0245, "\n".join(lines[:3]), fontsize=6.1,
                 color="#37474f", va="top", linespacing=1.22)

    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "reports", "figures"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    fig = plt.figure(figsize=(26, 15.5))
    ax = fig.add_axes((0.012, 0.035, 0.555, 0.885))
    ax2 = fig.add_axes((0.578, 0.035, 0.412, 0.885))

    draw_left(ax)
    draw_right(ax2)

    fig.text(0.5, 0.982,
             "图 8  玩法路线图（T1 观景塔）：主线 25 段（1F 大堂 → 天台俯瞰终局）· 6 个玩法阶段 · 竖井 / 断点 / 落差 / 锁钥一图读完",
             ha="center", fontsize=16.5, fontweight="bold", color="#102a43")
    fig.text(0.5, 0.958,
             "房间名 / 段长 / 锁钥 / 落差 / 环路数据同 r564_city_design.md §3 与 r564_city_figures.py PLAY（可复现）",
             ha="center", fontsize=9.2, color="#607d8b")

    p = os.path.join(a.out, "fig8_gameplay_route_map.png")
    fig.savefig(p, dpi=125, facecolor="white")
    plt.close(fig)
    print("saved", p)


if __name__ == "__main__":
    main()