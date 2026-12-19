# -*- coding: utf-8 -*-
"""
R569-city 第四轮深度学习图纸：F2 开放办公套件平面蓝图（与 tool/lib/city_tower.mjs 现行编码一致）
------------------------------------------------------------------------------------------
输出：reports/figures/fig13_f2_office_plan.png
口径：
  - 坐标全部为塔心相对坐标（Hammer 单位，1u=2.54cm），x 向右、y 向上（北）；
  - 尺寸/位置直接取自 city_tower.mjs 的 F2 cubicle 分支：32 工位（8 岛×4）、
    3 间玻璃会议室（8/6/6 人）、2 间主管室、北打印/档案带、南茶水协作区、
    28 个嵌入筒灯、6 盏局部灯、112u 矿棉板吊顶、56u 净宽门洞；
  - 本图是学习→设计→落地的对照蓝图，不修改 VMF；实际坐标以生成器与实拍为准。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon, Wedge

# 中文字体与负号（与 study3 图纸同口径）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

# —— 低饱和工程配色：仅用于区分空间叙事 ——
C = dict(
    ink="#1f2933", sub="#52606d", faint="#9aa5b1", grid="#d9dee4",
    paper="#faf9f5", panel="#f1efe8", wall="#2b2f33", core="#d9d5cc",
    glass="#7fb8c9", glass_fill="#e3f1f5", wood="#d9b382", desk="#c9d6e2",
    chair="#6b7a8a", counter="#bfa27a", plant="#7aa874", light="#e8b86b",
    accent="#b5523b", stair="#b5523b", office="#9db4c8",
)

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "reports", "figures", "fig13_f2_office_plan.png")


def rect(ax, x0, y0, x1, y1, fc="none", ec=C["ink"], lw=1.2, ls="-", hatch=None,
         alpha=1.0, z=2):
    """画一个矩形（坐标 x0,y0 → x1,y1，自动处理反向输入）。"""
    ax.add_patch(Rectangle((min(x0, x1), min(y0, y1)), abs(x1 - x0), abs(y1 - y0),
                           facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
                           hatch=hatch, alpha=alpha, zorder=z))


def label(ax, x, y, s, fs=8.2, color=None, ha="center", va="center", weight="normal",
          box=True, rot=0, z=12):
    """带纸底的小标注，避免压在网格/家具上不清楚。"""
    kw = dict(boxstyle="round,pad=0.18", fc=C["paper"], ec="none", alpha=0.84) if box else None
    ax.text(x, y, s, fontsize=fs, color=color or C["ink"], ha=ha, va=va,
            fontweight=weight, rotation=rot, zorder=z, bbox=kw)


def dim_h(ax, y, x0, x1, s, fs=8.0, color=None, va="bottom"):
    """横向尺寸线。"""
    col = color or C["sub"]
    ax.annotate("", xy=(x0, y), xytext=(x1, y),
                arrowprops=dict(arrowstyle="<->", color=col, lw=0.9, shrinkA=0, shrinkB=0), zorder=20)
    ax.plot([x0, x0], [y - 12, y + 12], color=col, lw=0.8, zorder=20)
    ax.plot([x1, x1], [y - 12, y + 12], color=col, lw=0.8, zorder=20)
    ax.text((x0 + x1) / 2, y + (9 if va == "bottom" else -9), s, ha="center", va=va,
            fontsize=fs, color=col, zorder=21,
            bbox=dict(boxstyle="round,pad=0.12", fc=C["paper"], ec="none", alpha=0.8))


def dim_v(ax, x, y0, y1, s, fs=8.0, color=None, side=1):
    """竖向尺寸线。"""
    col = color or C["sub"]
    ax.annotate("", xy=(x, y0), xytext=(x, y1),
                arrowprops=dict(arrowstyle="<->", color=col, lw=0.9, shrinkA=0, shrinkB=0), zorder=20)
    ax.plot([x - 12, x + 12], [y0, y0], color=col, lw=0.8, zorder=20)
    ax.plot([x - 12, x + 12], [y1, y1], color=col, lw=0.8, zorder=20)
    ax.text(x + side * 15, (y0 + y1) / 2, s, ha="left" if side > 0 else "right", va="center",
            fontsize=fs, color=col, zorder=21, rotation=90 if side < 0 else 0,
            bbox=dict(boxstyle="round,pad=0.12", fc=C["paper"], ec="none", alpha=0.8))


def glass_wall(ax, x0, y0, x1, y1):
    """玻璃隔断：浅蓝粗线 + 深蓝边，区别于世界墙与家具。"""
    ax.plot([x0, x1], [y0, y1], color=C["glass"], lw=4.2, solid_capstyle="butt", zorder=5)
    ax.plot([x0, x1], [y0, y1], color="#2c6577", lw=0.9, solid_capstyle="butt", zorder=6)


def draw_chair(ax, x, y, w=28.7, d=30.7, rot=0):
    """办公椅：小圆角块，按朝向旋转（deg）。"""
    r = plt.matplotlib.transforms.Affine2D().rotate_deg_around(x, y, rot) + ax.transData
    ax.add_patch(Rectangle((x - w / 2, y - d / 2), w, d, facecolor=C["chair"], edgecolor=C["ink"],
                           linewidth=0.6, alpha=0.92, zorder=9, transform=r))


def draw_desk(ax, cx, cy, w=79.2, d=34.0, rot=90):
    """工位桌：浅蓝矩形，默认 yaw=90（长边沿 X=79.2，深 Y=34）。"""
    if abs(rot - 90) < 1e-6:
        rect(ax, cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2, fc=C["desk"], ec="#44546a", lw=0.8, z=8)
    else:
        rect(ax, cx - d / 2, cy - w / 2, cx + d / 2, cy + w / 2, fc=C["desk"], ec="#44546a", lw=0.8, z=8)


def main():
    fig, ax = plt.subplots(figsize=(13.2, 13.2), dpi=180)
    fig.patch.set_facecolor(C["paper"])
    ax.set_facecolor(C["paper"])
    ax.set_xlim(-980, 980)
    ax.set_ylim(-980, 1010)
    ax.set_aspect("equal")
    ax.axis("off")

    # ================= 外框与轴网 =================
    for g in range(-800, 801, 100):
        ax.plot([-920, 920], [g, g], color=C["grid"], lw=0.45, zorder=0)
        ax.plot([g, g], [-920, 920], color=C["grid"], lw=0.45, zorder=0)
    # 塔壳内面 ±784（H=800, W=16），外壳厚 16u
    rect(ax, -800, -800, 800, 800, fc="#e8e4dc", ec=C["wall"], lw=3.0, z=3)
    rect(ax, -784, -784, 784, 784, fc="#fbfaf7", ec=C["wall"], lw=1.2, z=4)

    # ================= 核心筒（非电梯停靠层，封墙 + 楼梯出口） =================
    rect(ax, -368, -368, 368, 368, fc=C["core"], ec=C["wall"], lw=2.2, hatch="///", z=5)
    # 核心筒内部示意：电梯井 ±120、剪刀梯 A/B 井
    rect(ax, -120, -120, 120, 120, fc="#cfcbc2", ec=C["sub"], lw=1.0, ls="--", z=6)
    label(ax, 0, 12, "电梯井", fs=8.5, color=C["sub"], weight="bold")
    label(ax, 0, -22, "±120（F2 不停靠）", fs=7.0, color=C["sub"])
    rect(ax, -360, -360, -130, 360, fc="none", ec=C["stair"], lw=1.0, ls=(0, (4, 3)), z=6)
    rect(ax, 130, -360, 360, 360, fc="none", ec=C["stair"], lw=1.0, ls=(0, (4, 3)), z=6)
    label(ax, -245, -250, "剪刀梯 A 井\nx[-360,-130]", fs=7.2, color=C["stair"], rot=90)
    label(ax, 245, -250, "剪刀梯 B 井\nx[130,360]", fs=7.2, color=C["stair"], rot=90)
    # F2 楼梯 B 北出口：核心北墙 y=368，门洞 x[274,330]（净宽 56u，全高 144u）
    rect(ax, 274, 360, 330, 376, fc=C["paper"], ec=C["paper"], z=8)
    ax.plot([274, 274], [360, 376], color=C["stair"], lw=2.4, zorder=9)
    ax.plot([330, 330], [360, 376], color=C["stair"], lw=2.4, zorder=9)
    label(ax, 302, 404, "楼梯 B 出口 56u×144u（R569 新增）", fs=8.0, color=C["stair"], weight="bold")
    ax.annotate("", xy=(302, 386), xytext=(302, 470),
                arrowprops=dict(arrowstyle="->", color=C["stair"], lw=1.6), zorder=15)
    label(ax, -18, 0, "核心筒（F2 无候梯厅，四面 16u 封墙）", fs=9.2, color=C["ink"], weight="bold", rot=0)

    # ================= 玻璃隔断与门洞 =================
    # 东侧会议室组：x[506,784], y[6,362] 8 人 / y[-362,-6] 6 人
    glass_wall(ax, 494, 368, 783, 368)          # 房间组北边界
    glass_wall(ax, 494, -368, 783, -368)        # 房间组南边界
    glass_wall(ax, 500, -362, 500, -224)        # 西隔墙三段
    glass_wall(ax, 500, -152, 500, 152)
    glass_wall(ax, 500, 224, 500, 362)
    for yy in (-224, -152, 152, 224):           # 16×16 铝门框柱
        rect(ax, 492, yy - 4, 508, yy + 4, fc=C["sub"], ec="none", z=10)
    glass_wall(ax, 506, 0, 783, 0)              # 两室中间分隔
    # 西侧主管室组：x[-784,-506]
    glass_wall(ax, -783, 368, -494, 368)
    glass_wall(ax, -783, -368, -494, -368)
    glass_wall(ax, -500, -362, -500, -224)
    glass_wall(ax, -500, -152, -500, 152)
    glass_wall(ax, -500, 224, -500, 362)
    for yy in (-224, -152, 152, 224):
        rect(ax, -508, yy - 4, -492, yy + 4, fc=C["sub"], ec="none", z=10)
    glass_wall(ax, -783, 0, -506, 0)
    # 东南角 6 人会议室
    glass_wall(ax, 520, -783, 520, -626)
    glass_wall(ax, 520, -554, 520, -402)
    for yy in (-626, -554):
        rect(ax, 512, yy - 4, 528, yy + 4, fc=C["sub"], ec="none", z=10)
    glass_wall(ax, 514, -396, 783, -396)

    label(ax, 645, 338, "8 人玻璃会议室\ny[6,362]", fs=8.2, weight="bold")
    label(ax, 645, -335, "6 人玻璃会议室\ny[-362,-6]", fs=8.2, weight="bold")
    label(ax, 640, -748, "东南角 6 人玻璃会议室\ny[-784,-402]", fs=8.0, weight="bold")
    label(ax, -645, 338, "主管室 N\ny[6,362]", fs=8.2, weight="bold")
    label(ax, -645, -335, "主管室 S\ny[-362,-6]", fs=8.2, weight="bold")
    # 玻璃门洞标注
    for yy in (188, -188):
        label(ax, 500, yy, "56u 门洞", fs=6.8, color="#2c6577", rot=90)
        label(ax, -500, yy, "56u 门洞", fs=6.8, color="#2c6577", rot=90)
    label(ax, 520, -590, "56u 门洞", fs=6.8, color="#2c6577", rot=90)

    # ================= 北侧核心墙服务带 =================
    rect(ax, -360, 370, -304, 404, fc=C["wood"], ec=C["ink"], lw=0.7, z=8)    # 三联档案柜
    rect(ax, -284, 370, -216, 402, fc=C["wood"], ec=C["ink"], lw=0.7, z=8)    # 货架 1
    rect(ax, -204, 370, -136, 402, fc=C["wood"], ec=C["ink"], lw=0.7, z=8)    # 货架 2
    rect(ax, -125, 370, -5, 404, fc=C["counter"], ec=C["ink"], lw=0.9, z=8)   # 打印台
    label(ax, -65, 388, "打印台", fs=7.0, rot=0)
    rect(ax, -114, 374, -86, 400, fc="#8a6d4b", ec="none", z=9)               # 打印机
    rect(ax, -78, 378, -54, 394, fc="#6b5b45", ec="none", z=9)                # 电话
    rect(ax, -46, 380, -24, 394, fc="#b8b2a4", ec="none", z=9)                # 纸盘
    label(ax, -332, 430, "三联柜", fs=7.0)
    label(ax, -244, 430, "双货架", fs=7.0)
    label(ax, 40, 388, "饮水机", fs=6.8)
    label(ax, 128, 452, "绿植", fs=7.0)
    # 装饰性小圆（植物/饮水机/垃圾桶）
    for (x, y, r) in [(128, 408, 24), (-738, 58, 22), (-738, -58, 22), (742, 312, 20),
                      (742, -312, 20), (745, -730, 20), (380, -720, 24)]:
        ax.add_patch(Circle((x, y), r, facecolor=C["plant"], edgecolor="#3e6b3a", lw=0.8, alpha=0.9, zorder=9))

    # ================= 开放工位岛（8 岛 × 4 = 32 工位） =================
    def draw_island(cx, cy, tag=""):
        for sy in (-1, 1):
            for dx in (-39.6, 39.6):
                x = cx + dx
                y = cy + sy * 17
                draw_desk(ax, x, y, rot=90)
                # 显示器：放在桌面靠中线/远离坐人侧（与代码一致：y + sy*5）
                rect(ax, x - 9.5, y + sy * 5 - 1.2, x + 9.5, y + sy * 5 + 1.2,
                     fc="#3f4a59", ec="none", z=10)
                # 椅子：cy + sy*51
                draw_chair(ax, x, cy + sy * 51, rot=90 if sy < 0 else 270)
        if tag:
            label(ax, cx, cy, tag, fs=6.6, color=C["sub"], box=False, z=11)

    for i, cx in enumerate([-600, -300, 0, 300, 600], 1):
        draw_island(cx, 590, f"N{i}")
    for i, cx in enumerate([-380, -140, 100], 1):
        draw_island(cx, -590, f"S{i}")
    label(ax, 0, 720, "北环带：5 组 4 人工位岛（20 工位）· 桌 79.2×34u · 椅距桌外缘 17u", fs=9.0, weight="bold")
    label(ax, -140, -720, "南环带：3 组 4 人工位岛（12 工位）", fs=9.0, weight="bold")
    # 工位岛尺寸引线（给北 1 岛示例）
    dim_h(ax, 678, -600 - 79.2, -600 + 79.2, "岛宽 158.4u（2×79.2）", fs=7.0)
    dim_v(ax, -735, 590 - 64, 590 + 64, "含椅 128u", fs=7.0, side=-1)

    # ================= 主管室家具 =================
    for sy in (1, -1):
        cy = sy * 184
        rect(ax, -650 - 22.3, cy - 54.0, -650 + 22.3, cy + 54.0, fc=C["desk"], ec="#44546a", lw=0.8, z=8)  # 大班台
        draw_chair(ax, -702, cy, rot=90)    # 主管椅
        draw_chair(ax, -592, cy, rot=270)   # 访客椅
        rect(ax, -782, sy * 300 - 18, -754, sy * 300 + 18, fc=C["wood"], ec=C["ink"], lw=0.7, z=8)
    label(ax, -645, 115, "大班台+2 椅", fs=7.2)
    label(ax, -742, sy * 300 if False else -300 + 44, "文件柜", fs=6.6)

    # ================= 会议桌（3 间） =================
    def meeting_table(cx, cy, length, wid, seats):
        x0, x1 = cx - wid / 2, cx + wid / 2
        y0, y1 = cy - length / 2, cy + length / 2
        rect(ax, x0, y0, x1, y1, fc=C["wood"], ec="#6b4a2a", lw=1.2, z=8)       # 木台面 30u 高
        # 两条金属腿（8u 厚）
        for ly in (y0 + 14, y1 - 14):
            rect(ax, x0 + 10, ly - 4, x1 - 10, ly + 4, fc=C["sub"], ec="none", z=8.5)
        side = 3 if seats >= 8 else 2
        ys = [cy - 58, cy, cy + 58] if side == 3 else [cy - 40, cy + 40]
        for chy in ys:
            draw_chair(ax, x0 - 18, chy, rot=90)
            draw_chair(ax, x1 + 18, chy, rot=270)
        draw_chair(ax, cx, y0 - 20, rot=0)
        draw_chair(ax, cx, y1 + 20, rot=0)

    meeting_table(645, 184, 172, 60, 8)
    meeting_table(645, -184, 146, 58, 6)
    meeting_table(654, -590, 150, 58, 6)
    label(ax, 645, 184, "172×60u\n8 椅", fs=7.2)
    label(ax, 645, -184, "146×58u\n6 椅", fs=7.2)
    label(ax, 654, -590, "150×58u\n6 椅", fs=7.2)

    # ================= 南侧茶水 / 协作区 =================
    rect(ax, 210, -402, 350, -370, fc=C["counter"], ec=C["ink"], lw=0.9, z=8)   # 茶水台 140×32
    label(ax, 280, -386, "茶水台 140×32u", fs=7.0)
    rect(ax, 223, -395, 241, -377, fc="#5f5f5f", ec="none", z=9)               # 咖啡机
    rect(ax, 267, -398, 297, -376, fc="#4f4f4f", ec="none", z=9)               # 微波炉
    rect(ax, 360, -405, 384, -379, fc="#d7dde2", ec=C["ink"], lw=0.6, z=9)     # 小冰箱
    label(ax, 372, -432, "冰箱", fs=6.6)
    ax.add_patch(Circle((465, -420), 13, facecolor="#8fb6c8", edgecolor=C["ink"], lw=0.6, zorder=9))
    label(ax, 465, -454, "饮水机", fs=6.6)
    rect(ax, 478 - 21.95, -570 - 55.05, 478 + 21.95, -570 + 55.05, fc="#7388a6", ec=C["ink"], lw=0.7, z=8)  # 沙发 110×44
    label(ax, 500, -570, "沙发", fs=6.8, rot=90)
    rect(ax, 390, -592, 446, -548, fc=C["wood"], ec="#6b4a2a", lw=0.9, z=8)   # 茶几 56×44
    label(ax, 418, -570, "茶几", fs=6.8)
    label(ax, 318, -478, "茶水 / 协作区\nx[210,500]·y[-784,-368]", fs=8.0, weight="bold")

    # ================= 吊顶灯具：28 筒灯 + 6 局部灯 =================
    recessed = [
        (-600, 590), (-300, 590), (0, 590), (300, 590), (600, 590), (-400, 410), (0, 410), (400, 410),
        (-380, -590), (-140, -590), (100, -590), (-380, -430), (-140, -430), (100, -430), (280, -470),
        (430, -570), (430, -710), (440, 0), (440, 300), (440, -300), (645, 184), (645, -184), (654, -590),
        (-440, 0), (-440, 300), (-440, -300), (-645, 184), (-645, -184),
    ]
    for (x, y) in recessed:
        ax.add_patch(Circle((x, y), 7.6, facecolor=C["light"], edgecolor="#7a5a22", lw=0.7, zorder=11))
        ax.plot([x - 4, x + 4], [y, y], color="#7a5a22", lw=0.5, zorder=12)
        ax.plot([x, x], [y - 4, y + 4], color="#7a5a22", lw=0.5, zorder=12)
    local_lights = [(-645, 184, "暖 2700–3000K"), (-645, -184, "暖 2700–3000K"),
                    (645, 184, "中性 3600K"), (645, -184, "中性 3600K"), (654, -590, "中性 3600K"),
                    (405, -600, "暖 2800K")]
    for (x, y, _) in local_lights:
        ax.add_patch(plt.Polygon([[x - 13, y - 8], [x + 13, y - 8], [x, y + 11]], closed=True,
                                 facecolor="none", edgecolor=C["accent"], lw=1.1, zorder=12))
    label(ax, -745, 882, "○ 嵌入筒灯 ×28    △ 局部补光 ×6", fs=7.6, ha="left", color=C["sub"])

    # ================= 空间流线与尺寸标注 =================
    # 进入办公室的动线：北楼梯出口 → 北走道 → 向东/西分流
    ax.annotate("", xy=(302, 530), xytext=(302, 430),
                arrowprops=dict(arrowstyle="->", color=C["stair"], lw=2.0, connectionstyle="arc3,rad=0.0"), zorder=18)
    label(ax, 448, 500, "主入口动线\n楼梯 B → 北走道", fs=7.4, color=C["stair"], weight="bold")
    # 外环宽度：核心筒外皮 368 → 玻璃隔断 500（净走道 132u）
    dim_h(ax, 452, 368, 500, "东走道净宽 132u", fs=7.2)
    dim_h(ax, 470, 500, 506, "", fs=6.5)
    # 层高与吊顶说明
    label(ax, 0, 948, "F2 开放办公层平面蓝图 · 144u 层高 / 112u 矿棉板吊顶（2.84m）· 塔心相对坐标（u）",
          fs=11.0, weight="bold")
    label(ax, 0, 915, "32 工位（8 岛×4）· 3 间玻璃会议室（8/6/6 人）· 2 间主管室 · 茶水协作区 · 28 筒灯 + 6 局部灯 · 56u 玻璃门洞",
          fs=8.6, color=C["sub"])
    # 塔身总尺寸与模数
    dim_h(ax, -860, -800, 800, "塔身外框 1600u（40.64m）· 壳体 16u · 内净 1568u", fs=8.6)
    dim_v(ax, 852, -800, 800, "1600u", fs=8.6, side=1)
    # 北侧工位岛模数示意
    dim_h(ax, 836, -600, -300, "岛心距 300u（7.62m）", fs=7.4)

    # ================= 图例 =================
    lx, ly = -930, -930
    items = [
        ("纸底/世界墙", C["paper"], C["wall"]),
        ("核心筒封墙", C["core"], C["wall"]),
        ("玻璃隔断 12u", C["glass_fill"], C["glass"]),
        ("水磨石/工位桌", C["desk"], "#44546a"),
        ("木作台面/柜", C["wood"], C["ink"]),
        ("办公椅", C["chair"], C["ink"]),
        ("绿植", C["plant"], "#3e6b3a"),
        ("筒灯/局部灯", C["light"], C["accent"]),
    ]
    for i, (name, fc, ec) in enumerate(items):
        x = lx + (i % 4) * 215
        y = ly + (i // 4) * 34
        rect(ax, x, y - 11, x + 26, y + 11, fc=fc, ec=ec, lw=0.8, z=20)
        ax.text(x + 34, y, name, fontsize=7.4, va="center", color=C["sub"], zorder=21)
    label(ax, 645, -932, "R569 · city_c3（seed 3004）落地口径 · 数据源：tool/lib/city_tower.mjs F2 cubicle 分支",
          fs=7.6, color=C["sub"], ha="right", box=False)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.subplots_adjust(left=0.015, right=0.985, top=0.985, bottom=0.015)
    fig.savefig(OUT, dpi=180, facecolor=C["paper"])
    plt.close(fig)
    print("WROTE", OUT, os.path.getsize(OUT), "B")


if __name__ == "__main__":
    main()