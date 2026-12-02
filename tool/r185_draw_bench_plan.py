"""R185：绘制 metro_c3 西墙候车长椅的俯视/侧视布置图，证明不悬空、不入墙。

说明：这是静态几何验收图，不是游戏实拍；默认冒烟镜头俯角 49°，
长椅在 166 单位外会超出画面上沿，需要平视/抬视角才能看到。
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r185_metro_c3_bench_plan.png")

# 模型包围盒（来自 pak01_dir.vpk 内 small_cabinet/bench MDL 头，modelscale=1.0）
BENCH_MIN = (-17.0, -44.4, -19.9)
BENCH_MAX = (17.4, 44.5, 18.5)
ORIGIN = (-960.0, -2020.0, -747.0)
WALL_X = -978.4
FLOOR_Z = -767.0
CAM = (-794.39, -2019.36, -685.97)

BG = (14, 23, 38)
PANEL = (21, 34, 54)
GRID = (38, 58, 84)
TEXT = (226, 235, 245)
MUTED = (147, 168, 190)
CYAN = (84, 210, 235)
ORANGE = (255, 172, 82)
GREEN = (96, 210, 140)
RED = (240, 100, 100)


def font(size: int, bold: bool = False):
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    try:
        return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size)
    except OSError:
        return ImageFont.load_default()


def panel(draw, box, title):
    draw.rounded_rectangle(box, 10, fill=PANEL, outline=(55, 80, 110), width=2)
    draw.text((box[0] + 18, box[1] + 12), title, font=font(22, True), fill=TEXT)


def main():
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((44, 30), "metro_c3 西墙候车长椅 · R185 布置图", font=font(38, True), fill=TEXT)
    d.text((46, 82), "单位：Hammer units　|　静态几何验收，不是游戏实拍", font=font(18), fill=MUTED)

    # ---------- 俯视图 ----------
    top = (44, 120, 1556, 520)
    panel(d, top, "俯视：墙、长椅、默认机位")
    sx, sy = 4.8, 2.0
    ox, oy = top[0] + 80, top[1] + 60

    def px(x):
        return ox + (x + 1020) * sx

    def py(y):
        return oy + (y + 2110) * sy

    # 网格
    for x in range(-1020, -759, 20):
        d.line([(px(x), py(-2110)), (px(x), py(-1940))], fill=GRID, width=1)
    for y in range(-2110, -1939, 20):
        d.line([(px(-1020), py(y)), (px(-760), py(y))], fill=GRID, width=1)
    # 墙线
    d.line([(px(WALL_X), py(-2110)), (px(WALL_X), py(-1940))], fill=ORANGE, width=6)
    d.text((px(WALL_X) + 10, py(-2090)), "西墙 x=-978.4", font=font(16, True), fill=ORANGE)
    # 长椅矩形
    x0, x1 = ORIGIN[0] + BENCH_MIN[0], ORIGIN[0] + BENCH_MAX[0]
    y0, y1 = ORIGIN[1] + BENCH_MIN[1], ORIGIN[1] + BENCH_MAX[1]
    d.rounded_rectangle([px(x0), py(y0), px(x1), py(y1)], 4, fill=(57, 91, 70), outline=GREEN, width=3)
    d.text((px(x0) + 4, py((y0 + y1) / 2) - 10), "候车长椅\n34.5 × 89", font=font(14, True), fill=TEXT)
    # 默认机位
    cx, cy = px(CAM[0]), py(CAM[1])
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=CYAN)
    d.text((cx + 14, cy - 24), "默认出生点/镜头\n(-794, -2019)", font=font(14, True), fill=CYAN)
    # 视线
    d.line([(cx, cy), (px((x0 + x1) / 2), py((y0 + y1) / 2))], fill=CYAN, width=2)
    d.text((top[0] + 20, top[1] + 48), "长椅沿 Y 轴展开 89 单位，贴西墙，不挡出生点", font=font(15), fill=MUTED)

    # ---------- 侧视图 ----------
    side = (44, 555, 1556, 860)
    panel(d, side, "侧视：落地高度与视线关系（沿 X 看）")
    sx2, sz = 4.8, 2.0
    ox2, oz = side[0] + 80, side[1] + 55

    def px2(x):
        return ox2 + (x + 1020) * sx2

    def pz(z):
        return oz + (-670 - z) * sz

    for x in range(-1020, -759, 20):
        d.line([(px2(x), pz(-790)), (px2(x), pz(-650))], fill=GRID, width=1)
    for z in range(-790, -649, 10):
        d.line([(px2(-1020), pz(z)), (px2(-760), pz(z))], fill=GRID, width=1)
    # 地面与墙
    d.line([(px2(-1020), pz(FLOOR_Z)), (px2(-760), pz(FLOOR_Z))], fill=ORANGE, width=5)
    d.text((px2(-1018), pz(FLOOR_Z) + 8), "地面 z=-767", font=font(14, True), fill=ORANGE)
    d.line([(px2(WALL_X), pz(-790)), (px2(WALL_X), pz(-650))], fill=ORANGE, width=5)
    # 长椅侧面
    bx0, bx1 = ORIGIN[0] + BENCH_MIN[0], ORIGIN[0] + BENCH_MAX[0]
    bz0, bz1 = ORIGIN[2] + BENCH_MIN[2], ORIGIN[2] + BENCH_MAX[2]
    d.rectangle([px2(bx0), pz(bz1), px2(bx1), pz(bz0)], fill=(57, 91, 70), outline=GREEN, width=3)
    d.text((px2(bx0) + 8, pz(bz1) - 30), "坐面/靠背 38.4 高", font=font(14, True), fill=TEXT)
    # 底部间隙 0.1
    d.line([(px2(bx0), pz(bz0)), (px2(bx1), pz(bz0))], fill=GREEN, width=2)
    d.text((px2(bx1) + 8, pz(bz0) - 16), "底部离地 0.1，视觉落地", font=font(13), fill=GREEN)
    # 墙间距 1.0
    d.line([(px2(bx1), pz(-760)), (px2(WALL_X), pz(-760))], fill=GREEN, width=2)
    d.text((px2(WALL_X) - 150, pz(-758) - 2), "背板离墙 1.4", font=font(13), fill=GREEN)
    # 镜头视线
    camx, camz = px2(CAM[0]), pz(CAM[2])
    d.ellipse([camx - 7, camz - 7, camx + 7, camz + 7], fill=CYAN)
    d.text((camx + 12, camz - 22), "镜头 z=-686", font=font(14, True), fill=CYAN)
    d.line([(camx, camz), (px2((bx0 + bx1) / 2), pz((bz0 + bz1) / 2))], fill=CYAN, width=2)
    d.text((side[0] + 20, side[3] - 26), "长椅底 -766.9，地面 -767.0；顶 -728.5，位于视平线下方 42.2", font=font(15), fill=MUTED)

    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    main()
