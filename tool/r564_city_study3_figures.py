# -*- coding: utf-8 -*-
r"""
R564-city 第三轮深度学习原创图纸（学习用设计输入，尚未实施）
----------------------------------------------------------------
产出一组“先学后做”建筑图纸，全部数值为 Hammer 单位（1u = 2.54cm）：
  fig9_t1_v2_section.png        T1 v2（方案 B）全塔竖向剖面：大堂/办公/天空大堂/观景天台/塔冠/桅杆
  fig10_t1_v2_floor_plan.png    T1 v2 标准层平面：核心筒 + 环廊 + 进深 + 16 开间 + 家具/房间套件
  fig11_t1_interior_kit.png     标准层室内剖面 + 吊顶/灯具套件 + 双层高室内观景厅剖面
  fig12_t1_crown_facade.png     T1 v2 立面与塔冠：16 开间幕墙分格、分段退台与桅杆

口径说明：
  - 全部尺寸来自作者学习与设计推导，不是实机测量结果；
  - 图中没有复制任何外部图片，只把学习到的空间规律转译为原创数字图纸；
  - 方案 B 的落地仍以生成器/编译/门禁实测为准，本脚本不修改 VMF。
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

U_M = 0.0254           # 1 Hammer 单位 = 2.54cm
PLAYER_H = 72.0        # 玩家身高（u）

# ---- 统一配色：低饱和、用于区分空间叙事，不做花哨装饰 ----
C = dict(
    ink="#1f2933", sub="#52606d", faint="#9aa5b1", grid="#d9dee4",
    paper="#faf9f5", panel="#f1efe8",
    lobby="#e8b86b", office="#9db4c8", sky="#6fb3b8", obs="#426a8c",
    terrace="#a9c7a0", mech="#9b9b96", crown="#c4a68a", spire="#5c6b73",
    wall="#2b2f33", glass="#bfe0e8", wood="#d9b382", accent="#b5523b",
)

# =====================================================================
# 方案 B 竖向参数（study2 提出，study3 细化；落地前仍可主代理裁定微调）
# =====================================================================
Z_LOBBY_TOP = 432.0       # 1F 大堂：挑高 3 个模数 = 10.97m（对齐 ESB 三层高入口大厅）
Z_STD_TOP = 1728.0        # F2–F10 标准办公：9 层 ×144u = 32.92m 累计
Z_SKY_TOP = 2016.0        # F11 天空大堂 + 室内观景厅：通高 288u = 7.32m
Z_TERRACE_TOP = 2160.0    # F12 室外观景天台：144u 层高（楼面 2016）
Z_CROWN_TOP = 2880.0      # 塔冠 + 桅杆尖：720u = 18.29m（占总高 25%）
TOTAL_H = Z_CROWN_TOP
FP = 1600.0               # 标准层外框 1600×1600u = 40.64m
CORE = 720.0              # 核心筒 720×720u = 18.29m
RING = 128.0              # 环廊净宽 128u = 3.25m
BAY = 100.0               # 开间 100u = 2.54m，16 开间
STORY = 144.0
SLAB = 16.0


def setup_ax(ax, xlim, ylim, title=None):
    """统一的工程图底色、坐标范围与淡网格。"""
    ax.set_facecolor(C["paper"])
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.tick_params(colors=C["sub"], labelsize=8)
    for s in ax.spines.values():
        s.set_color(C["grid"])
    if title:
        ax.set_title(title, fontsize=13, color=C["ink"], fontweight="bold", pad=10)


def dim_v(ax, x, y0, y1, text, color=None, fs=8, side=1):
    """竖向尺寸线（带端部短斜杠）。side=1 文字在右，-1 在左。"""
    color = color or C["sub"]
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0))
    ax.plot([x - 12, x + 12], [y0, y0], color=color, lw=0.8)
    ax.plot([x - 12, x + 12], [y1, y1], color=color, lw=0.8)
    ax.text(x + side * 16, (y0 + y1) / 2, text, ha="left" if side > 0 else "right",
            va="center", fontsize=fs, color=color)


def dim_h(ax, y, x0, x1, text, color=None, fs=8, va="bottom"):
    """横向尺寸线。"""
    color = color or C["sub"]
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0))
    ax.plot([x0, x0], [y - 12, y + 12], color=color, lw=0.8)
    ax.plot([x1, x1], [y - 12, y + 12], color=color, lw=0.8)
    ax.text((x0 + x1) / 2, y + (10 if va == "bottom" else -10), text,
            ha="center", va=va, fontsize=fs, color=color)


def text_note(ax, x, y, s, fs=8.5, color=None, ha="left", va="center", weight="normal"):
    """带浅底的小标注，避免压在网格线上看不清。"""
    ax.text(x, y, s, fontsize=fs, color=color or C["ink"], ha=ha, va=va,
            fontweight=weight, zorder=8,
            bbox=dict(boxstyle="round,pad=0.25", fc=C["paper"], ec="none", alpha=0.82))


def draw_player(ax, x, z0=0, scale=1.0, color=None):
    """画一个 72u 高的玩家比例剪影（用于判断空间压迫感）。"""
    color = color or C["ink"]
    h = PLAYER_H * scale
    ax.add_patch(Rectangle((x - 7 * scale, z0), 14 * scale, 0.62 * h,
                           fc=color, ec="none", alpha=0.85, zorder=7))
    ax.add_patch(Circle((x, z0 + 0.80 * h), 7.5 * scale, fc=color, ec="none", zorder=7))
    ax.plot([x - 6 * scale, x + 6 * scale], [z0 + 0.60 * h, z0 + 0.60 * h],
            color=color, lw=1.2, zorder=7)


# =====================================================================
# fig9：T1 v2 全塔竖向剖面
# =====================================================================
def fig9_section(outdir):
    fig, ax = plt.subplots(figsize=(14.2, 15.2), dpi=160)
    fig.patch.set_facecolor(C["paper"])
    setup_ax(ax, (-2250, 1750), (-190, 3190))
    ax.set_xlabel("X（u，以塔心为 0；1u = 2.54cm）", fontsize=9, color=C["sub"])
    ax.set_ylabel("Z 相对首层地面（u）", fontsize=9, color=C["sub"])

    half = FP / 2.0

    # 地面线与场地
    ax.fill_between([-1150, 1500], -150, 0, color="#e2ded2", zorder=0)
    ax.plot([-1150, 1500], [0, 0], color=C["ink"], lw=1.6, zorder=3)
    ax.text(-1120, -82, "首层地面 Z=0（世界坐标 gz=483）", fontsize=8.5, color=C["sub"])

    # ---- 外轮廓分段：自下而上 ----
    # 1F 大堂 0–432（3 个模数，10.97m）
    ax.add_patch(Rectangle((-half, 0), FP, Z_LOBBY_TOP, fc=C["lobby"], ec=C["wall"], lw=1.6, alpha=0.72))
    # F2–F10 办公 432–1728（9 层）
    ax.add_patch(Rectangle((-half, Z_LOBBY_TOP), FP, Z_STD_TOP - Z_LOBBY_TOP,
                           fc=C["office"], ec=C["wall"], lw=1.6, alpha=0.62))
    # F11 天空大堂 + 室内观景厅 1728–2016（通高玻璃）
    ax.add_patch(Rectangle((-half, Z_STD_TOP), FP, Z_SKY_TOP - Z_STD_TOP,
                           fc=C["sky"], ec=C["wall"], lw=1.6, alpha=0.72))
    # F12 天台楼面 2016–2160：外围画成通透露台，中央是机房/核心帽
    ax.add_patch(Rectangle((-half, Z_SKY_TOP), FP, 10, fc=C["terrace"], ec=C["wall"], lw=1.2))
    ax.add_patch(Rectangle((-half, Z_SKY_TOP + 10), half - 512, Z_TERRACE_TOP - Z_SKY_TOP - 10,
                           fc=C["terrace"], ec="none", alpha=0.45))
    ax.add_patch(Rectangle((512, Z_SKY_TOP + 10), half - 512, Z_TERRACE_TOP - Z_SKY_TOP - 10,
                           fc=C["terrace"], ec="none", alpha=0.45))
    ax.add_patch(Rectangle((-512, Z_SKY_TOP + 10), 1024, Z_TERRACE_TOP - Z_SKY_TOP - 10,
                           fc="#c9cfc4", ec=C["wall"], lw=1.0, alpha=0.85))
    # 露台女儿墙 56u 高（按项目门禁要求）
    ax.plot([-half, -512], [Z_TERRACE_TOP, Z_TERRACE_TOP], color=C["wall"], lw=2.0)
    ax.plot([512, half], [Z_TERRACE_TOP, Z_TERRACE_TOP], color=C["wall"], lw=2.0)

    # 塔冠三段退台 + 桅杆 2160–2880
    ax.add_patch(Rectangle((-576, Z_TERRACE_TOP), 1152, 288, fc=C["mech"], ec=C["wall"], lw=1.5, alpha=0.86))
    ax.add_patch(Rectangle((-448, 2448), 896, 96, fc=C["crown"], ec=C["wall"], lw=1.5, alpha=0.88))
    ax.add_patch(Rectangle((-352, 2544), 704, 96, fc=C["crown"], ec=C["wall"], lw=1.5, alpha=0.88))
    ax.add_patch(Rectangle((-192, 2640), 384, 96, fc=C["crown"], ec=C["wall"], lw=1.5, alpha=0.88))
    ax.add_patch(Polygon([(-128, 2736), (128, 2736), (22, 2880), (-22, 2880)],
                         closed=True, fc=C["spire"], ec=C["wall"], lw=1.5))
    ax.plot([0, 0], [2880, 3010], color=C["spire"], lw=1.4)

    # 塔冠竖向百叶（视觉说明，不是实际几何）
    for x in range(-540, 541, 48):
        ax.plot([x, x], [Z_TERRACE_TOP + 14, 2448 - 12], color="#6f7470", lw=0.55, alpha=0.65)
    # 退台上的竖向肋
    for x in range(-420, 421, 60):
        ax.plot([x, x], [2458, 2640], color="#8f7d6b", lw=0.45, alpha=0.5)

    # ---- 楼层线 / 幕墙横缝 ----
    for z in [432, 576, 720, 864, 1008, 1152, 1296, 1440, 1584, 1728, 1872, 2016]:
        lw = 1.4 if z in (Z_LOBBY_TOP, 1728, 2016) else 0.7
        ax.plot([-half, half], [z, z], color="#3d4a52" if z < 2016 else C["wall"], lw=lw, alpha=0.65)
        ax.plot([-half, half], [z + 16, z + 16], color="#3d4a52", lw=0.35, alpha=0.35)

    # F11 双层高观景厅的落地玻璃竖梃 + 中间横梃
    for x in range(-780, 781, 100):
        ax.plot([x, x], [1728, 2016], color="#2e4a55", lw=0.8 if x % 500 else 1.2, alpha=0.7)
    ax.plot([-half, half], [1728 + 96, 1728 + 96], color="#2e4a55", lw=1.2, alpha=0.8)
    ax.plot([-half, half], [2016 - 64, 2016 - 64], color="#2e4a55", lw=0.6, alpha=0.6)

    # ---- 核心筒 + 电梯井 ----
    ax.plot([-CORE / 2, -CORE / 2, CORE / 2, CORE / 2],
            [0, 2016, 2016, 0], color=C["ink"], lw=1.2, ls=(0, (5, 3)), alpha=0.8)
    # 两部可乘电梯：左侧直通梯，右侧错层梯
    for x0, x1 in [(-56, -10), (10, 56)]:
        ax.plot([x0, x0, x1, x1], [0, 2016, 2016, 0], color="#31424d", lw=1.4, alpha=0.9)
    express_stops = [0, 864, 1440, 1728, 2016]  # 1F / F5 / F9 / 11F 天空大堂 / 12F 天台
    local_stops = [0, 432, 576, 720, 864, 1008, 1152, 1296, 1440, 1584, 1728, 2016]
    for z in express_stops:
        ax.add_patch(Rectangle((-62, z + 10), 52, 8, fc=C["accent"], ec="none", zorder=6))
    for z in local_stops:
        ax.add_patch(Rectangle((10, z + 10), 46, 5, fc="#31424d", ec="none", zorder=6))
    text_note(ax, 78, 1860, "左侧红点：直通梯停靠\n1F / F5 / F9 / 11F 天空大堂 / 12F 天台", fs=8.2)

    # ---- 左侧主尺寸链（文字在左，避免压住塔身剖面） ----
    xdim = -1010
    dim_v(ax, xdim, 0, Z_LOBBY_TOP, "1F 大堂 432u\n10.97m / 3 模数", fs=8.3, side=-1)
    dim_v(ax, xdim, Z_LOBBY_TOP, Z_STD_TOP, "F2–F10 办公 1296u\n9 层 ×144u（3.66m）", fs=8.3, side=-1)
    dim_v(ax, xdim, Z_STD_TOP, Z_SKY_TOP, "F11 天空/观景 288u\n7.32m 通高", fs=8.3, color="#2f6d75", side=-1)
    dim_v(ax, xdim, Z_SKY_TOP, Z_TERRACE_TOP, "F12 观景天台 144u", fs=8.3, side=-1)
    dim_v(ax, xdim, Z_TERRACE_TOP, Z_CROWN_TOP, "塔冠+桅杆 720u\n18.29m / 占总高 25%", fs=8.3, side=-1)
    dim_v(ax, -1710, 0, Z_CROWN_TOP, "总高 2880u = 73.15m\n= 40.0 × 玩家身高", color=C["accent"], fs=8.8, side=-1)

    # 右侧分段比例
    xr = 900
    ax.plot([xr, xr], [0, TOTAL_H], color=C["faint"], lw=0.8)
    for z0, z1, lab, col in [
        (0, Z_STD_TOP, "可使用 0–1728u：60.0%\n（1F 大堂 + F2–F10 九层办公）", C["office"]),
        (Z_STD_TOP, Z_TERRACE_TOP, "天空/观景 1728–2160u：15.0%\n（F11 通高观景 + F12 天台）", C["sky"]),
        (Z_TERRACE_TOP, TOTAL_H, "塔冠/桅杆 2160–2880u：25.0%\n（三段退台 + 百叶 + 桅杆）", C["crown"]),
    ]:
        ax.plot([xr - 14, xr + 14], [z0, z0], color=col, lw=2.2)
        ax.plot([xr - 14, xr + 14], [z1, z1], color=col, lw=2.2)
        ax.text(xr + 26, (z0 + z1) / 2, lab, fontsize=8.8, va="center", color=C["ink"],
                bbox=dict(boxstyle="round,pad=0.35", fc=C["paper"], ec="none", alpha=0.9))

    # 楼层名（贴在剖面上）
    for z, name in [(216, "1F"), (504, "2F"), (648, "3F"), (792, "4F"), (936, "5F"),
                    (1080, "6F"), (1224, "7F"), (1368, "8F"), (1512, "9F"), (1656, "10F"),
                    (1872, "11F"), (2088, "12F")]:
        text_note(ax, -half + 26, z, name, fs=8.5, color="#1f2933")
    # 大堂和观景厅的功能小字
    text_note(ax, -760, 312, "主大堂：南北/东西轴向 + 电梯厅\n三层通高 432u=10.97m，通高石柱 + 暖光藻井", fs=8.0)
    text_note(ax, -735, 1908, "F11 室内观景厅：288u 通高\n100u 落地玻璃 + 96u 横梃\n深色镜面地坪 / 角部锥形巨柱", fs=7.8)
    text_note(ax, 620, 2088, "F12 天台：开放观景，女儿墙 56u", fs=8.2, ha="right")

    # 玩家比例尺：首层 2 个，F11 观景厅 1 个
    draw_player(ax, 520, 0)
    draw_player(ax, 520, 1728, color="#16323b")
    ax.annotate("72u 玩家", xy=(540, 36), xytext=(610, 70), fontsize=8, color=C["ink"],
                arrowprops=dict(arrowstyle="->", color=C["ink"], lw=0.7))

    # 真实案例对照放到图底两栏，不遮挡塔身
    notes_left = (
        "学习到的规律 → 本方案转译\n"
        "• ESB：退台塔冠 + 桅杆 + 三跨入口轴线 → 三段式塔冠 720u，首层轴向大堂\n"
        "• 1WTC / 台北 101：双层通高落地玻璃观景层 → F11 288u 通高观景厅 + 100u 玻璃分格\n"
        "• 上海中心：9 区垂直分区 + 空中大堂 → F12 天台 + F11 天空大堂，电梯可实际乘坐\n"
        "• 办公规范：层高 3.6–4.1m，净高 ≥2.7m → 层高 144u（3.66m），吊顶后净高 112u（2.84m）"
    )
    ax.text(-2230, -158, "图 9｜T1 v2（方案 B）全塔竖向剖面｜学习用设计输入，未实施｜1u=2.54cm｜玩家 72u",
            fontsize=8, color=C["sub"])
    ax.grid(True, color=C["grid"], lw=0.3, alpha=0.4)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.20)
    fig.text(0.035, 0.165, notes_left, fontsize=8.3, color=C["ink"], va="top", linespacing=1.65,
             bbox=dict(boxstyle="round,pad=0.55", fc=C["panel"], ec=C["grid"], lw=0.8))
    p = os.path.join(outdir, "fig9_t1_v2_section.png")
    fig.savefig(p, facecolor=C["paper"])
    plt.close(fig)
    return p


# =====================================================================
# fig10：T1 v2 标准层平面
# =====================================================================
def _desk_cluster(ax, x, y, n=4, angle=0, scale=1.0):
    """画一组 4 人对坐办公桌：每桌 56×28u，围成 112×56u 岛。"""
    import math
    a = math.radians(angle)
    for i in range(n):
        # 以中心为原点，左右各两桌
        dx = (-30 if i % 2 == 0 else 30) * scale
        dy = (-28 if i < 2 else 28) * scale
        px = dx * math.cos(a) - dy * math.sin(a) + x
        py = dx * math.sin(a) + dy * math.cos(a) + y
        r = Rectangle((px - 28 * scale, py - 14 * scale), 56 * scale, 28 * scale,
                      angle=angle, fc="#f7f4ec", ec=C["sub"], lw=0.6, zorder=4)
        ax.add_patch(r)
        # 椅子小方块
        cx = (dx + (0 if i < 2 else 0)) * math.cos(a) - (dy + (14 if i < 2 else -14)) * math.sin(a) + x
        cy = (dx) * math.sin(a) + (dy + (14 if i < 2 else -14)) * math.cos(a) + y
        ax.add_patch(Rectangle((cx - 7 * scale, cy - 7 * scale), 14 * scale, 14 * scale,
                               angle=angle, fc=C["office"], ec=C["sub"], lw=0.4, zorder=5))


def _meeting_table(ax, x, y, w=180, h=72, seats=8, angle=0):
    """会议室长桌 + 椅子。"""
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, angle=angle,
                           fc="#f5efe2", ec=C["sub"], lw=0.7, zorder=4))
    for i in range(seats // 2):
        t = -w / 2 + (i + 0.5) * (w / (seats // 2))
        ax.add_patch(Circle((x + t, y - h / 2 - 15), 10, fc=C["wood"], ec=C["sub"], lw=0.4, zorder=5))
        ax.add_patch(Circle((x + t, y + h / 2 + 15), 10, fc=C["wood"], ec=C["sub"], lw=0.4, zorder=5))


def fig10_plan(outdir):
    fig = plt.figure(figsize=(15.2, 9.0), dpi=160)
    fig.patch.set_facecolor(C["paper"])
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.04)
    ax = fig.add_subplot(gs[0, 0])
    setup_ax(ax, (-1020, 1020), (-1140, 1150))
    ax.set_title("图 10｜T1 v2 标准办公层平面（F2–F10 通用骨架）", fontsize=13,
                 color=C["ink"], fontweight="bold", pad=10)

    half = FP / 2.0
    # 外框 1600×1600 + 幕墙厚度示意
    ax.add_patch(Rectangle((-half, -half), FP, FP, fc="#eff1f2", ec=C["wall"], lw=2.0, zorder=1))
    ax.add_patch(Rectangle((-half + 18, -half + 18), FP - 36, FP - 36,
                           fc="#e6ebee", ec="#7f95a3", lw=0.8, zorder=1))

    # 16 开间网格与编号
    for i in range(17):
        x = -half + i * BAY
        ax.plot([x, x], [-half, -half - 26], color=C["sub"], lw=0.6)
        ax.plot([x, x], [half, half + 26], color=C["sub"], lw=0.6)
    for i in range(16):
        x = -half + (i + 0.5) * BAY
        ax.text(x, half + 54, str(i + 1), ha="center", va="center", fontsize=6.5, color=C["sub"])
        ax.text(x, -half - 55, str(i + 1), ha="center", va="center", fontsize=6.5, color=C["sub"])

    # 核心筒：外墙 16u 厚 + 内部房间
    core_h = CORE / 2.0
    ax.add_patch(Rectangle((-core_h, -core_h), CORE, CORE, fc="#d7dadd", ec=C["wall"], lw=2.4, zorder=3))
    # 电梯厅（中央）
    ax.add_patch(Rectangle((-118, -70), 236, 220, fc="#f4e7c7", ec=C["sub"], lw=0.8, zorder=4))
    # 两部客梯井 88×130
    for x0 in (-112, -18):
        ax.add_patch(Rectangle((x0, -140), 88, 130, fc="#c8d0d6", ec=C["wall"], lw=1.0, zorder=4))
        ax.plot([x0, x0 + 88], [-140, -10], color=C["wall"], lw=0.45, alpha=0.5, zorder=5)
        ax.plot([x0, x0 + 88], [-10, -140], color=C["wall"], lw=0.45, alpha=0.5, zorder=5)
    # 楼梯 A（东）/ 楼梯 B（西）
    for x0, lab in [(52, "楼梯 A"), (-246, "楼梯 B")]:
        ax.add_patch(Rectangle((x0, 78), 150, 178, fc="#d9e2e6", ec=C["wall"], lw=0.9, zorder=4))
        y = 92
        for k in range(9):
            ax.plot([x0 + 10, x0 + 140], [y, y], color=C["sub"], lw=0.45, zorder=5)
            y += 17
        ax.text(x0 + 75, 168, lab, ha="center", va="center", fontsize=7, color=C["sub"], zorder=6)
    # 卫生间（东北 / 东南）
    for y0, lab in [(-330, "女卫"), (-166, "男卫")]:
        ax.add_patch(Rectangle((196, y0), 138, 150, fc="#cfe0e6", ec=C["wall"], lw=0.8, zorder=4))
        for k in range(4):
            ax.add_patch(Rectangle((214 + k * 28, y0 + 92), 20, 36, fc="none", ec=C["sub"], lw=0.5, zorder=5))
        ax.text(265, y0 + 46, lab, ha="center", va="center", fontsize=7, color=C["sub"], zorder=6)
    # 机房/储藏/清洁（西北）
    ax.add_patch(Rectangle((-338, 186), 56, 150, fc="#d9d5cb", ec=C["wall"], lw=0.8, zorder=4))
    ax.add_patch(Rectangle((-338, 14), 56, 150, fc="#d9d5cb", ec=C["wall"], lw=0.8, zorder=4))
    text_note(ax, -310, 262, "设备", fs=6.8, ha="center")
    text_note(ax, -310, 88, "储藏", fs=6.8, ha="center")
    # 核心筒内走道
    ax.add_patch(Rectangle((-132, 160), 184, 96, fc="#eceff1", ec="none", zorder=2))
    text_note(ax, 0, 42, "电梯厅", fs=8.5, ha="center", weight="bold")
    text_note(ax, 0, -222, "客梯 A / B\n（可乘，非摆设）", fs=7.2, ha="center")

    # 环廊 128u：核心筒外壁 360 → 488
    outer = core_h + RING
    ax.add_patch(Rectangle((-outer, -outer), outer * 2, outer * 2,
                           fc="#f6ead2", ec="#c9a55c", lw=0.9, ls="--", zorder=2, alpha=0.75))
    # 核心筒覆盖在环廊之上（视觉上让环廊成为一圈）
    ax.add_patch(Rectangle((-core_h, -core_h), CORE, CORE, fc="#d7dadd", ec=C["wall"], lw=2.4, zorder=3))

    # 8 根外圈结构巨柱（4 角 + 4 边中），64×64
    piers = [(-768, -768), (704, -768), (-768, 704), (704, 704),
             (-32, -768), (-32, 704), (-768, -32), (704, -32)]
    for x, y in piers:
        ax.add_patch(Rectangle((x, y), 64, 64, fc=C["wall"], ec="none", zorder=6, alpha=0.9))

    # ---- 外环 312u 进深：分区与家具（避免“空壳”） ----
    # 南侧：协作休息 + 茶水
    ax.add_patch(Rectangle((-480, -742), 452, 236, fc="#e7d8c4", ec="#b59d7c", lw=0.6, zorder=2, alpha=0.8))
    # 茶水台 / 沙发组
    ax.add_patch(Rectangle((-430, -540), 190, 32, fc=C["wood"], ec=C["sub"], lw=0.6, zorder=4))
    for cx, cy in [(-180, -610), (-180, -680), (-80, -640), (-300, -660)]:
        ax.add_patch(Rectangle((cx - 36, cy - 22), 72, 44, fc="#efe6d5", ec=C["sub"], lw=0.5, zorder=4))
    ax.add_patch(Circle((-50, -560), 22, fc=C["wood"], ec=C["sub"], lw=0.6, zorder=4))
    text_note(ax, -256, -534, "协作休息区 + 茶水台（南）", fs=7.4)

    # 东侧：3 间会议室（各 220×230）
    for i, y0 in enumerate([-60, 190, 440]):
        ax.add_patch(Rectangle((500, y0), 276, 212, fc="#dce6ea", ec="#6e8794", lw=0.7, zorder=3))
        _meeting_table(ax, 638, y0 + 106, w=150 if i != 1 else 176, h=64, seats=6 if i != 1 else 8)
        ax.text(520, y0 + 190, ["会议室 6 人", "会议室 8 人", "会议室 6 人"][i],
                fontsize=7, color=C["sub"], zorder=7)
    ax.add_patch(Rectangle((500, 690), 130, 56, fc="#efe6d5", ec=C["sub"], lw=0.5, zorder=3))
    text_note(ax, 512, 718, "电话间", fs=6.8)

    # 北侧：开放工位岛 4 组 + 主管室 2 间
    for i, x0 in enumerate([-360, -170, 20, 210]):
        _desk_cluster(ax, x0 + 60, 640, n=4, angle=0)
    ax.add_patch(Rectangle((-470, 500), 190, 110, fc="#e7e0d1", ec="#9b8a6e", lw=0.6, zorder=3))
    ax.add_patch(Rectangle((250, 500), 190, 110, fc="#e7e0d1", ec="#9b8a6e", lw=0.6, zorder=3))
    ax.add_patch(Rectangle((-440, 530), 80, 40, fc=C["wood"], ec=C["sub"], lw=0.5, zorder=4))
    ax.add_patch(Rectangle((280, 530), 80, 40, fc=C["wood"], ec=C["sub"], lw=0.5, zorder=4))
    text_note(ax, -460, 568, "主管室 ×2", fs=7.0)
    text_note(ax, -130, 710, "北侧开放工位 ×16（4 组 4 人岛）", fs=7.4)

    # 西侧：开放工位岛 4 组 + 打印/储物
    for y0 in [-370, -160, 50, 260]:
        _desk_cluster(ax, -642, y0 + 40, n=4, angle=90)
    ax.add_patch(Rectangle((-768, 490), 236, 120, fc="#e7e0d1", ec="#9b8a6e", lw=0.6, zorder=3))
    text_note(ax, -650, 550, "打印 / 储物 / 服务器", fs=7.0, ha="center")
    text_note(ax, -610, -442, "西侧开放工位 ×16（4 组 4 人岛）", fs=7.2, ha="center")

    # 门洞示意：核心筒→环廊 4 个 56u 净宽门（去掉墙线示意）
    for x, y in [(-28, -360), (-28, 360), (-360, -28), (360, -28)]:
        ax.add_patch(Rectangle((x, y), 56, 10 if abs(y) > 300 else 10,
                               fc=C["lobby"], ec=C["sub"], lw=0.4, zorder=9))
    # 外框门（安全出口）：南侧、北侧
    for x in (-328, 272):
        ax.add_patch(Rectangle((x, -half + 8), 56, 12, fc=C["lobby"], ec=C["sub"], lw=0.4, zorder=9))

    # ---- 尺寸标注 ----
    dim_h(ax, -955, -half, half, "标准层 1600u = 40.64m（16 开间 ×100u）", fs=9)
    dim_h(ax, 1010, -core_h, core_h, "核心筒 720u = 18.29m（占平面 20.25%）", fs=8.5)
    # 右侧进深链：核心壁 360 → 环廊 488 → 外框 800
    ax.annotate("", xy=(outer, 0), xytext=(core_h, 0),
                arrowprops=dict(arrowstyle="<->", color="#9b6a13", lw=1.0))
    ax.plot([core_h, outer], [0, 0], color="#9b6a13", lw=0.8, ls=":")
    text_note(ax, 424, -300, "环廊\n128u", fs=7.2, ha="center", color="#7a5210")
    ax.annotate("", xy=(half, -450), xytext=(outer, -450),
                arrowprops=dict(arrowstyle="<->", color=C["sub"], lw=1.0))
    text_note(ax, 640, -415, "进深 312u = 7.92m", fs=7.6, ha="center")
    dim_v(ax, -866, -half, -outer, "南侧 312u", fs=8)
    dim_v(ax, 866, outer, half, "北侧 312u", fs=8)

    # ---- 右侧分析栏 ----
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_facecolor(C["paper"])
    ax2.axis("off")
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 100)

    ax2.text(0.2, 96, "设计规则 → 平面转译", fontsize=15, color=C["ink"], fontweight="bold")
    rules = [
        ("① 平面骨架（沿用已验收 T1）", [
            "40.64m 见方、核心 720u、环廊 128u、进深 312u",
            "16 开间 ×100u：真实幕墙分格模数",
            "8 根外圈结构柱 64×64u（4 角 + 4 边中）",
        ]),
        ("② 内部密度（解决“空壳”的量化抓手）", [
            "本层：开放工位 32（8 组 4 人岛）+ 主管室 2 + 会议室 3（20 座）",
            "协作区 1 + 茶水台 1 + 电话间 1 + 储物/机房",
            "真实 ESB 78F：23,186 RSF / 171–195 人",
            "按面积折算 1317m² → 约 104–119 人，与 110–165 估算同量级",
            "本轮目标：每层非灯光实体 ≥28、家具种类 ≥5、道具 ≥20",
        ]),
        ("③ 吊顶与设备（后续室内剖面详图）", [
            "吊顶完成面 112u（2.84m），保留 16u 管线夹层",
            "600×600mm 矿棉板 = 24×24u；灯盘 24×48u",
            "木格栅 8u 条 + 8u 缝（大堂/协作区）",
            "裸顶层：风管 Ø32u + 120u 长线型吊灯",
        ]),
        ("④ Source 引擎落地约束（dakang233 书 p124–144）", [
            "小尺度装饰、台阶、线条 → func_detail，避免切碎 visleaf",
            "真正挡视线的大墙/楼板保持 world solid",
            "门洞用 func_areaportal 控 portal 预算（书 p142–144）",
            "未见表面 tools/toolsnodraw；照明用烘焙 light + 发光贴图",
            "当前 portal 10698，改造后需继续保持门禁余量",
        ]),
        ("⑤ 与现状的关系", [
            "v2 是学习推导的设计输入，未改生成器",
            "沿用 c2 已验证的材质池与 NAV 门禁流程",
            "下一步：主代理裁定 v2 最小落地切片（先做标准层室内套件）",
        ]),
    ]
    y = 89.5
    for head, lines in rules:
        ax2.text(0.2, y, head, fontsize=10.2, color=C["accent"], fontweight="bold")
        y -= 3.4
        for ln in lines:
            ax2.text(0.45, y, "• " + ln, fontsize=8.6, color=C["ink"], wrap=True)
            y -= 2.65
        y -= 0.9
    ax2.text(0.2, 1.5, "证据：reports/r564_city_study3_deep.md｜图由 tool/r564_city_study3_figures.py 生成",
             fontsize=7.2, color=C["sub"])

    fig.subplots_adjust(left=0.04, right=0.985, top=0.94, bottom=0.05)
    p = os.path.join(outdir, "fig10_t1_v2_floor_plan.png")
    fig.savefig(p, facecolor=C["paper"])
    plt.close(fig)
    return p


# =====================================================================
# fig11：标准层室内剖面 + 吊顶套件 + 观景厅剖面
# =====================================================================
def fig11_interior(outdir):
    fig = plt.figure(figsize=(15.2, 9.6), dpi=160)
    fig.patch.set_facecolor(C["paper"])
    gs = fig.add_gridspec(2, 2, width_ratios=[1.28, 1.0], height_ratios=[0.95, 1.18], wspace=0.08, hspace=0.24)

    # ---- 左上：标准办公层室内剖面（贴窗切） ----
    ax = fig.add_subplot(gs[0, 0])
    setup_ax(ax, (-240, 560), (-20, 226))
    ax.set_title("图 11｜标准办公层室内剖面与吊顶套件（u）", fontsize=13,
                 color=C["ink"], fontweight="bold", pad=8)

    # 楼板：本层 0–16，上层 128–144
    ax.add_patch(Rectangle((-120, 0), 540, 16, fc="#b9bfc5", ec=C["wall"], lw=1.0))
    ax.add_patch(Rectangle((-120, 128), 540, 16, fc="#b9bfc5", ec=C["wall"], lw=1.0))
    ax.plot([-120, 420], [0, 0], color=C["wall"], lw=1.8)
    ax.plot([-120, 420], [128, 128], color=C["wall"], lw=0.9, alpha=0.5)
    ax.plot([-120, 420], [144, 144], color=C["sub"], lw=0.6, ls="--", alpha=0.6)

    # 吊顶完成面 112–120：矿棉板 + T 龙骨 + 嵌入灯盘
    ax.add_patch(Rectangle((-120, 112), 480, 8, fc="#f3f1ea", ec=C["sub"], lw=0.7))
    for x in range(-116, 360, 24):
        ax.plot([x, x], [112, 120], color="#b0b6bb", lw=0.45)
    for x0 in (-70, 36, 142, 248):
        ax.add_patch(Rectangle((x0, 116), 48, 4, fc="#ffeaa0", ec="#b38d2c", lw=0.5, zorder=5))
        for k in range(4):
            ax.plot([x0 + 6 + k * 12, x0 + 18 + k * 12], [124, 140], color="#e7c558", lw=0.35, alpha=0.35)
    # 风管 32u 高（示意为 14u 在此剖面内的投影，标注写真实 Ø32u）
    ax.add_patch(Rectangle((-64, 121), 128, 7, fc="#c9d2d7", ec=C["sub"], lw=0.5, alpha=0.8))
    ax.text(-64 + 64, 124.5, "风管（实际 Ø32u）", fontsize=6.2, ha="center", va="center", color=C["sub"])

    # 左墙 + 门洞（门 56×108）
    ax.add_patch(Rectangle((-120, 0), 16, 128, fc="#d5d8da", ec=C["wall"], lw=0.8))
    ax.add_patch(Rectangle((34, 0), 56, 108, fc="#f6f1e6", ec=C["sub"], lw=0.7, zorder=4))
    ax.add_patch(Circle((82, 52), 3.2, fc="#8b6a3d", ec="none", zorder=5))
    ax.text(62, 54, "门洞 56×108u", rotation=90, ha="center", va="center", fontsize=6.8, color=C["sub"])
    # 轻质隔墙（门右侧）
    ax.add_patch(Rectangle((108, 0), 8, 112, fc="#d5d8da", ec=C["sub"], lw=0.6, zorder=3))

    # 办公桌组 + 显示器 + 椅 + 屏风
    ax.add_patch(Rectangle((160, 0), 136, 30, fc=C["wood"], ec=C["sub"], lw=0.7, zorder=4))
    ax.add_patch(Rectangle((160, 30), 136, 4, fc="#7b5d3b", ec="none", zorder=5))
    for x0 in (196, 258):
        ax.add_patch(Rectangle((x0, 46), 8, 18, fc="#2f3d45", ec="none", zorder=5))       # 显示器 18u 高
        ax.add_patch(Rectangle((x0 + 2, 38), 4, 8, fc="#5e6b73", ec="none", zorder=4))     # 支架
        ax.add_patch(Rectangle((x0 - 16, 36), 40, 4, fc="#6b7780", ec=C["sub"], lw=0.4, zorder=4))  # 键盘
    # 屏风顶 50u
    ax.add_patch(Rectangle((224, 30), 4, 20, fc="#6d7880", ec=C["sub"], lw=0.4, zorder=5))
    for cx in (134, 306):
        ax.add_patch(Rectangle((cx - 9, 18), 18, 6, fc="#5d6d78", ec=C["sub"], lw=0.4, zorder=4))
        ax.add_patch(Rectangle((cx - 2, 36), 4, 34, fc="#5d6d78", ec=C["sub"], lw=0.4, zorder=4))
        ax.plot([cx, cx], [0, 18], color=C["sub"], lw=1.0)
        ax.plot([cx - 8, cx + 8], [0, 0], color=C["sub"], lw=1.4)

    # 外圈结构柱 64×64 + 玻璃幕墙（窗台 0）
    ax.add_patch(Rectangle((320, 0), 64, 128, fc=C["wall"], ec="none", alpha=0.92))
    ax.text(352, 64, "结构柱\n64×64u", fontsize=7.0, color="#f7f5ef", ha="center", va="center", zorder=8)
    ax.add_patch(Rectangle((386, 0), 8, 128, fc=C["glass"], ec="#3d606c", lw=0.8, alpha=0.8))
    ax.add_patch(Rectangle((394, 0), 6, 128, fc="#9fc6cf", ec="#3d606c", lw=0.8, alpha=0.75))
    ax.plot([384, 402], [0, 0], color=C["wall"], lw=1.6)
    ax.plot([384, 402], [128, 128], color=C["wall"], lw=1.4)

    # 眼高 62u 参考线
    ax.plot([-118, 384], [62, 62], color=C["accent"], lw=0.7, ls=":")
    text_note(ax, 122, 76, "站姿眼高 62u（1.57m）", fs=6.8, color=C["accent"])

    # 安静尺寸箭头 + 旋转小标签
    ax.annotate("", xy=(-104, 0), xytext=(-104, 144),
                arrowprops=dict(arrowstyle="<->", color=C["sub"], lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(-113, 72, "层高 144u（3.66m）", rotation=90, va="center", ha="center", fontsize=7.2, color=C["sub"])
    ax.annotate("", xy=(-78, 0), xytext=(-78, 112),
                arrowprops=dict(arrowstyle="<->", color="#7a5210", lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(-67, 56, "净高 112u（2.84m）", rotation=90, va="center", ha="center", fontsize=7.2, color="#7a5210")
    ax.annotate("", xy=(420, 0), xytext=(420, 128),
                arrowprops=dict(arrowstyle="<->", color=C["sub"], lw=0.8, shrinkA=0, shrinkB=0))
    ax.text(430, 62, "结构净空 128u", rotation=90, va="center", ha="center", fontsize=7.2, color=C["sub"])
    ax.annotate("", xy=(452, 112), xytext=(452, 128),
                arrowprops=dict(arrowstyle="<->", color=C["sub"], lw=0.7, shrinkA=0, shrinkB=0))
    ax.text(462, 120, "16u 夹层", rotation=90, va="center", ha="center", fontsize=6.8, color=C["sub"])

    # 玩家尺度
    draw_player(ax, 508, 0, scale=1.0, color="#2b3a42")
    ax.text(508, 80, "玩家 72u", fontsize=7.0, ha="center", color=C["sub"])

    # 顶部图例盒（关键标高 + 家具）
    legend = (
        "关键标高（相对本层地面）\n"
        "层高 144u = 3.66m ｜ 吊顶完成面 112u = 2.84m ｜ 管线夹层 16u\n"
        "家具：桌面 30u = 0.76m ｜ 椅座 18u ｜ 屏风顶 50u ｜ 显示器顶 64u\n"
        "门窗：门洞净宽 56u × 净高 108u（项目门禁口径）"
    )
    ax.text(-232, 220, legend, fontsize=7.4, va="top", color=C["ink"], linespacing=1.55,
            bbox=dict(boxstyle="round,pad=0.35", fc=C["panel"], ec=C["grid"], lw=0.6))

    # ---- 左下：F11 天空大堂 + 室内观景厅剖面 ----
    ax3 = fig.add_subplot(gs[1, 0])
    setup_ax(ax3, (-230, 680), (-72, 340))
    ax3.set_title("F11 天空大堂 + 室内观景厅剖面（通高 288u = 7.32m）", fontsize=11.5,
                  color=C["ink"], fontweight="bold", pad=8)

    # 玻璃整体浅底
    ax3.add_patch(Rectangle((0, 0), 360, 288, fc=C["glass"], ec="none", alpha=0.16, zorder=1))
    # 地板（深色镜面石材 32u 模数）+ 下/上楼板
    ax3.add_patch(Rectangle((0, -16), 360, 16, fc="#aeb5ba", ec=C["wall"], lw=0.9))
    ax3.plot([0, 360], [0, 0], color=C["wall"], lw=1.8)
    for x in range(0, 361, 32):
        ax3.plot([x, x], [0, 0], color="#6b7f8a", lw=0.5, alpha=0.45)
    ax3.add_patch(Rectangle((0, 288), 360, 16, fc="#aeb5ba", ec=C["wall"], lw=0.9))
    # 天花：深色格栅 + 筒灯
    ax3.add_patch(Rectangle((0, 274), 360, 14, fc="#5c666b", ec=C["wall"], lw=0.8))
    for x in range(20, 360, 40):
        ax3.add_patch(Circle((x, 281), 4, fc="#ffeaa0", ec="#b38d2c", lw=0.4, zorder=5))

    # 玻璃幕墙分格：竖梃 + 96u 横梃
    for x in (0, 360):
        ax3.plot([x, x], [0, 288], color="#2e4a55", lw=2.4)
    for x in (100, 200, 300):
        ax3.plot([x, x], [0, 96], color="#2e4a55", lw=1.3)
        ax3.plot([x, x], [96, 288], color="#2e4a55", lw=1.8)
    ax3.plot([0, 360], [96, 96], color="#2e4a55", lw=2.2)

    # 角部锥形巨柱（上宽下窄的梯形，取自 1WTC 观察）
    ax3.add_patch(Polygon([(30, 0), (84, 0), (102, 288), (48, 288)],
                          closed=True, fc="#e3e1d9", ec=C["wall"], lw=1.2, zorder=4))
    ax3.add_patch(Polygon([(300, 0), (354, 0), (340, 288), (286, 288)],
                          closed=True, fc="#e3e1d9", ec=C["wall"], lw=1.2, zorder=4))
    ax3.text(66, 152, "锥形巨柱", fontsize=7.2, color=C["sub"], rotation=90, ha="center", va="center", zorder=6)
    ax3.text(320, 152, "锥形巨柱", fontsize=7.2, color=C["sub"], rotation=90, ha="center", va="center", zorder=6)

    # 长凳、望远镜、人
    ax3.add_patch(Rectangle((120, 0), 90, 18, fc="#3d4a52", ec="none", zorder=5))
    ax3.add_patch(Rectangle((126, 18), 78, 6, fc="#7b8b93", ec="none", zorder=5))
    ax3.plot([232, 232], [0, 54], color="#2f3d45", lw=2.0, zorder=6)
    ax3.add_patch(Rectangle((226, 54), 22, 10, fc="#2f3d45", ec="none", zorder=6))
    draw_player(ax3, 266, 0, scale=1.0, color="#203038")
    ax3.text(266, 82, "人 72u", fontsize=7.0, ha="center", color=C["sub"], zorder=7)

    # 尺寸标注（全部留在坐标范围内）
    ax3.annotate("", xy=(-22, 0), xytext=(-22, 96),
                 arrowprops=dict(arrowstyle="<->", color=C["sub"], lw=0.9, shrinkA=0, shrinkB=0))
    ax3.text(-38, 48, "横梃 96u\n（2.44m）", fontsize=7.4, ha="right", va="center", color=C["sub"])
    dim_v(ax3, 520, 0, 288, "通高 288u = 7.32m", fs=8.0, side=1)
    dim_h(ax3, -42, 0, 100, "玻璃分格 100u = 2.54m", fs=7.4, va="top")

    text_note(ax3, 178, 238, "上部 192u 高透玻璃 + 下部 96u 防护玻璃/栏板", fs=7.6, ha="center")
    ax3.text(400, 176, "深色镜面地坪\n32u 模数（反射城市与结构）", fontsize=7.2, ha="left", va="center",
             color=C["sub"], linespacing=1.5)

    # ---- 右上：3 种吊顶套件 ----
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_facecolor(C["paper"])
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 100)
    ax2.axis("off")
    ax2.set_title("吊顶套件（平面仰视示意，24u 模数）", fontsize=11.5,
                  color=C["ink"], fontweight="bold", pad=8)

    ax2.add_patch(Rectangle((2, 49), 40, 43, fc="#f1efe9", ec=C["sub"], lw=0.8))
    for i in range(1, 10):
        ax2.plot([2 + i * 4, 2 + i * 4], [49, 92], color="#c9ced2", lw=0.5)
        ax2.plot([2, 42], [49 + i * 4.3, 49 + i * 4.3], color="#c9ced2", lw=0.5)
    for x0, y0 in [(6, 83), (26, 62)]:
        ax2.add_patch(Rectangle((x0, y0), 16, 8, fc="#ffeaa0", ec="#b38d2c", lw=0.8))
    ax2.text(22, 44, "A｜矿棉板 24×24u\n+ 嵌入式灯盘 24×48u", fontsize=8.0, ha="center", va="top", color=C["ink"])

    ax2.add_patch(Rectangle((54, 49), 42, 43, fc="#f5ead8", ec=C["sub"], lw=0.8))
    for i in range(1, 12):
        x = 54 + i * 3.4
        ax2.add_patch(Rectangle((x, 49), 1.5, 43, fc=C["wood"], ec="none"))
    ax2.add_patch(Rectangle((78, 49), 2.2, 43, fc="#ffeaa0", ec="#b38d2c", lw=0.4))
    ax2.text(75, 44, "B｜木格栅 8u 条 + 8u 缝\n+ 嵌入线性灯（大堂/协作）", fontsize=8.0, ha="center", va="top", color=C["ink"])

    ax2.add_patch(Rectangle((2, 11), 94, 25, fc="#2f3a40", ec=C["sub"], lw=0.8))
    for y0 in (17, 26):
        ax2.add_patch(Rectangle((6, y0), 86, 3.5, fc="#8e9aa2", ec="none", alpha=0.8))
    for x0 in (12, 46, 76):
        ax2.add_patch(Rectangle((x0, 23), 18, 2.4, fc="#ffeaa0", ec="#b38d2c", lw=0.3))
    ax2.text(50, 7, "C｜裸顶 + 风管 Ø32u + 线型吊灯 120u 长（改造层）", fontsize=7.8,
             ha="center", va="center", color=C["sub"])

    # ---- 右下：材质与灯光色板 ----
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.set_facecolor(C["paper"])
    ax4.set_xlim(0, 100)
    ax4.set_ylim(0, 100)
    ax4.axis("off")
    ax4.set_title("材质与灯光色板（由实景观察转译，不做贴图复制）", fontsize=11.5,
                  color=C["ink"], fontweight="bold", pad=8)

    swatches = [
        ("清水混凝土（外墙）", "#9aa2a2", "粗粝冷灰，16u 分缝/拉杆孔"),
        ("微水泥（内墙）", "#d8d3c7", "哑光大板，弱反射，接缝 8u"),
        ("矿棉板（吊顶）", "#f1efe9", "吸音，24×24u 格，灯盘 24×48u"),
        ("木格栅（吊顶/墙面）", "#c79a67", "暖色，8/8u 条缝，藏线性灯"),
        ("深色水磨石/镜面地坪", "#333b40", "低粗糙度，反射城市与灯带"),
        ("幕墙玻璃（观景层）", "#9fc6cf", "半透明+反射，100u 分格"),
        ("古铜/黄铜（门套/导视）", "#8b6b45", "电梯门套、楼层牌、壁灯"),
        ("暖光发光面（2700–3000K）", "#ffd98f", "藻井/灯槽，焦点照明，不刺眼"),
    ]
    for i, (name, col, note) in enumerate(swatches):
        colx = 2 if i % 2 == 0 else 52
        row = i // 2
        y0 = 82 - row * 19
        ax4.add_patch(Rectangle((colx, y0), 11, 12, fc=col, ec=C["sub"], lw=0.6))
        ax4.text(colx + 14, y0 + 8.6, name, fontsize=8.4, color=C["ink"], fontweight="bold")
        ax4.text(colx + 14, y0 + 3.2, note, fontsize=7.2, color=C["sub"])

    ax4.text(2, 5.0,
             "照明层级（照片观察归纳，非引擎实测）：停留/到达空间用暖光 2700–3000K；办公区中性 4000K；\n"
             "室外天光偏冷。每个空间只留 1 个视觉焦点（端景浮雕 / 观景窗 / 电梯门套）。",
             fontsize=7.6, color=C["sub"], va="top", linespacing=1.45)

    fig.text(0.035, 0.012, "证据：reports/r564_city_study3_deep.md｜图由 tool/r564_city_study3_figures.py 生成｜学习用设计输入，未实施",
             fontsize=7.2, color=C["sub"])
    fig.subplots_adjust(left=0.04, right=0.985, top=0.94, bottom=0.055)
    p = os.path.join(outdir, "fig11_t1_interior_kit.png")
    fig.savefig(p, facecolor=C["paper"])
    plt.close(fig)
    return p


# =====================================================================
# fig12：立面与塔冠
# =====================================================================
def fig12_facade(outdir):
    fig = plt.figure(figsize=(15.4, 9.4), dpi=160)
    fig.patch.set_facecolor(C["paper"])
    gs = fig.add_gridspec(1, 2, width_ratios=[0.95, 1.05], wspace=0.07)
    ax = fig.add_subplot(gs[0, 0])
    setup_ax(ax, (-2180, 1280), (-160, 3060))
    ax.set_title("图 12｜T1 v2 立面与塔冠（三段式 + 退台 + 桅杆）", fontsize=13,
                 color=C["ink"], fontweight="bold", pad=10)

    half = FP / 2.0
    ax.plot([-1150, 1150], [0, 0], color=C["ink"], lw=1.5)
    ax.fill_between([-1150, 1150], -110, 0, color="#e2ded2", zorder=0)

    # 基座（0–432）：三层通高石材基座 + 三跨门洞
    ax.add_patch(Rectangle((-half, 0), FP, 432, fc="#cfc4ae", ec=C["wall"], lw=1.5))
    for x in range(int(-half), int(half) + 1, 100):
        ax.plot([x, x], [0, 432], color="#8f8573", lw=0.7)
    ax.plot([-half, half], [288, 288], color="#a99980", lw=0.7, ls="--", alpha=0.7)
    for x0 in (-28, -228, 172):
        ax.add_patch(Rectangle((x0, 0), 56, 108, fc="#4d5d66", ec=C["ink"], lw=0.8))
    text_note(ax, 0, 348, "入口三跨：中跨主门 + 两侧门厅\n大堂 432u（3 模数，10.97m）", fs=7.2, ha="center")

    # 标准办公段 432–1728：16 开间 ×9 层
    ax.add_patch(Rectangle((-half, 432), FP, 1296, fc=C["office"], ec=C["wall"], lw=1.2, alpha=0.5))
    for i in range(16):
        x = -half + i * BAY
        for z in range(432, 1728, 144):
            ax.add_patch(Rectangle((x + 4, z + 16), BAY - 8, 112, fc=C["glass"], ec="#3f6370", lw=0.35, alpha=0.9))
            if (i * 7 + (z // 144) * 3) % 5 == 0:
                ax.add_patch(Rectangle((x + 8, z + 24), BAY - 16, 96, fc="#ffe6a8", ec="none", alpha=0.55))
        ax.plot([x, x], [432, 1728], color="#5f7884", lw=0.7)

    # F11 天空大堂/观景厅 1728–2016
    ax.add_patch(Rectangle((-half, 1728), FP, 288, fc=C["sky"], ec=C["wall"], lw=1.2, alpha=0.35))
    for i in range(16):
        x = -half + i * BAY
        ax.add_patch(Rectangle((x + 4, 1728), BAY - 8, 288, fc=C["glass"], ec="#2e4a55", lw=0.5, alpha=0.92))
    ax.plot([-half, half], [1728 + 96, 1728 + 96], color="#2e4a55", lw=2.0)
    for i in range(17):
        x = -half + i * BAY
        ax.plot([x, x], [1728, 2016], color="#2e4a55", lw=1.0)
    text_note(ax, 0, 1872, "F11 天空大堂 + 室内观景厅\n通高 288u + 100u 落地玻璃 + 96u 横梃", fs=8.0, ha="center")

    # F12 天台 2016–2160
    ax.add_patch(Rectangle((-half, 2016), FP, 10, fc=C["terrace"], ec=C["wall"], lw=1.0))
    for x in range(int(-half), int(half) + 1, 50):
        ax.plot([x, x], [2026, 2160], color="#6f8b6a", lw=0.6, alpha=0.6)
    ax.plot([-half, -512], [2160, 2160], color=C["wall"], lw=2.0)
    ax.plot([512, half], [2160, 2160], color=C["wall"], lw=2.0)
    ax.add_patch(Rectangle((-512, 2026), 1024, 134, fc="#c9cfc4", ec=C["wall"], lw=1.0))
    text_note(ax, 0, 2088, "F12 观景天台（女儿墙 56u）", fs=7.6, ha="center")

    # 塔冠 + 桅杆
    ax.add_patch(Rectangle((-576, 2160), 1152, 288, fc=C["mech"], ec=C["wall"], lw=1.4))
    for x in range(-540, 541, 36):
        ax.plot([x, x], [2172, 2436], color="#6f7470", lw=0.55, alpha=0.65)
    ax.add_patch(Rectangle((-448, 2448), 896, 96, fc=C["crown"], ec=C["wall"], lw=1.4))
    ax.add_patch(Rectangle((-352, 2544), 704, 96, fc=C["crown"], ec=C["wall"], lw=1.4))
    ax.add_patch(Rectangle((-192, 2640), 384, 96, fc=C["crown"], ec=C["wall"], lw=1.4))
    ax.add_patch(Polygon([(-128, 2736), (128, 2736), (22, 2880), (-22, 2880)],
                         closed=True, fc=C["spire"], ec=C["wall"], lw=1.4))
    ax.plot([0, 0], [2880, 2990], color=C["spire"], lw=1.5)

    # 左侧尺寸链（文字在左，避免压住立面）
    xdim = -1120
    dim_v(ax, xdim, 0, 432, "大堂基座 432u\n（10.97m，3 模数）", fs=7.8, side=-1)
    dim_v(ax, xdim, 432, 1728, "标准办公\n9 层×144u", fs=7.8, side=-1)
    dim_v(ax, xdim, 1728, 2016, "F11 天空大堂/观景\n288u（7.32m）", fs=7.8, color="#2f6d75", side=-1)
    dim_v(ax, xdim, 2016, 2160, "F12 天台 144u", fs=7.8, side=-1)
    dim_v(ax, xdim, 2160, 2880, "塔冠+桅杆 720u\n占总高 25%", fs=7.8, side=-1)
    dim_v(ax, -1640, 0, 2880, "总高 2880u\n= 73.15m\n= 40.0×玩家", fs=8.2, color=C["accent"], side=-1)
    dim_h(ax, -82, -half, half, "1600u = 40.64m（16 开间）", fs=8.6)

    # ---- 右侧：上=幕墙开间大样，下=塔冠轮廓 ----
    gs_r = gs[0, 1].subgridspec(2, 1, height_ratios=[0.82, 1.08], hspace=0.20)

    ax_b = fig.add_subplot(gs_r[0, 0])
    setup_ax(ax_b, (-150, 345), (-96, 392))
    ax_b.set_title("幕墙标准开间大样（100u）", fontsize=11.5, color=C["ink"], fontweight="bold", pad=8)
    bx0, bz0 = 20, 62
    ax_b.add_patch(Rectangle((bx0, bz0), 200, 288, fc="#eef2f4", ec=C["wall"], lw=1.0))
    for i in range(2):
        for j in range(2):
            x = bx0 + i * 100
            z = bz0 + j * 144
            ax_b.add_patch(Rectangle((x + 6, z + 16), 88, 112, fc=C["glass"], ec="#3f6370", lw=0.7))
            ax_b.add_patch(Rectangle((x, z), 100, 16, fc="#aab3b9", ec=C["wall"], lw=0.4))
            ax_b.plot([x, x], [z, z + 144], color="#5d737f", lw=3.0)
            ax_b.plot([x + 6, x + 94], [z + 72, z + 72], color="#5d737f", lw=0.8)
    dim_h(ax_b, bz0 - 32, bx0, bx0 + 100, "100u = 2.54m", fs=7.8, va="top")
    dim_v(ax_b, bx0 - 22, bz0, bz0 + 144, "144u", fs=7.8, side=-1)
    dim_v(ax_b, bx0 + 224, bz0 + 16, bz0 + 128, "玻璃 112u\n（2.84m）", fs=7.4, side=1)
    ax_b.annotate("竖梃 6u（0.15m）", xy=(bx0 + 100, bz0 + 90), xytext=(bx0 + 132, bz0 + 208),
                  fontsize=7.2, color=C["sub"],
                  bbox=dict(boxstyle="round,pad=0.2", fc=C["paper"], ec="none", alpha=0.85),
                  arrowprops=dict(arrowstyle="->", color=C["sub"], lw=0.6))
    ax_b.annotate("楼板/窗间墙 16u", xy=(bx0 + 34, bz0 + 8), xytext=(bx0 - 128, bz0 + 312),
                  fontsize=7.2, color=C["sub"], arrowprops=dict(arrowstyle="->", color=C["sub"], lw=0.6))
    ax_b.text(bx0, -88, "窗台 0（通高窗）｜每层 1 块 100×112u 玻璃 + 16u 窗间墙",
              fontsize=7.4, color=C["sub"], va="bottom")

    ax_c = fig.add_subplot(gs_r[1, 0])
    setup_ax(ax_c, (-760, 1120), (-154, 830))
    ax_c.set_title("塔冠轮廓与三级退台（2160–2880u，720u = 总高 25%）", fontsize=11.5,
                   color=C["ink"], fontweight="bold", pad=8)
    base = 40
    ax_c.plot([-600, 600], [base, base], color=C["ink"], lw=1.2)
    # 塔冠轮廓：高 0–720（对应 2160–2880）
    ax_c.add_patch(Rectangle((-576, base), 1152, 288, fc=C["mech"], ec=C["wall"], lw=1.3))
    for x in range(-540, 541, 36):
        ax_c.plot([x, x], [base + 14, base + 274], color="#6f7470", lw=0.5, alpha=0.55)
    ax_c.add_patch(Rectangle((-448, base + 288), 896, 96, fc=C["crown"], ec=C["wall"], lw=1.3))
    ax_c.add_patch(Rectangle((-352, base + 384), 704, 96, fc=C["crown"], ec=C["wall"], lw=1.3))
    ax_c.add_patch(Rectangle((-192, base + 480), 384, 96, fc=C["crown"], ec=C["wall"], lw=1.3))
    ax_c.add_patch(Polygon([(-128, base + 576), (128, base + 576), (22, base + 720), (-22, base + 720)],
                           closed=True, fc=C["spire"], ec=C["wall"], lw=1.3))
    ax_c.plot([0, 0], [base + 720, base + 790], color=C["spire"], lw=1.4)

    # 右侧文字说明
    notes_x = 625
    for y, txt, col in [
        (base + 150, "2160–2448：设备百叶冠\n1152u 宽 × 288u 高", C["ink"]),
        (base + 336, "2448–2544：第 1 级退台 896u 宽", C["ink"]),
        (base + 432, "2544–2640：第 2 级退台 704u 宽", C["ink"]),
        (base + 528, "2640–2736：第 3 级退台 384u 宽", C["ink"]),
        (base + 660, "2736–2880：桅杆 144u", C["ink"]),
    ]:
        ax_c.text(notes_x, y, txt, fontsize=7.6, va="center", color=col)

    dim_v(ax_c, -610, base, base + 720, "720u\n= 25% 总高", fs=7.8, side=-1)
    ax_c.text(-730, -140, "学习要点（ESB 等实例 → 本项目）\n"
                                    "• 退台产生真实轮廓层次，不再是整面假窗\n"
                                    "• 百叶带与竖向肋让塔冠“有构造”\n"
                                    "• 顶部非使用段控制在总高 25%",
               fontsize=7.3, va="bottom", color=C["sub"], linespacing=1.45)

    fig.text(0.035, 0.012, "证据：reports/r564_city_study3_deep.md｜图由 tool/r564_city_study3_figures.py 生成｜学习用设计输入，未实施",
             fontsize=7.2, color=C["sub"])
    fig.subplots_adjust(left=0.035, right=0.985, top=0.93, bottom=0.055)
    p = os.path.join(outdir, "fig12_t1_crown_facade.png")
    fig.savefig(p, facecolor=C["paper"])
    plt.close(fig)
    return p

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                  "reports", "figures"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    paths = [
        fig9_section(args.out),
        fig10_plan(args.out),
        fig11_interior(args.out),
        fig12_facade(args.out),
    ]
    for p in paths:
        print("WROTE", p)


if __name__ == "__main__":
    main()
