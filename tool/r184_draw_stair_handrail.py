# R184：按 route.json 的真实世界坐标画楼梯侧剖面，标出踏步与新增扶手。
# 只用于静态核对，不是游戏内截图；当前游戏启动仍随机 0x80000003。
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
ROUTE = ROOT / "maps" / "maze_route_shape.route.json"
OUT = ROOT / "reports" / "r184_stair_handrail_section.png"

W, H = 1600, 900
LEFT, RIGHT = 90, 1540
TOP, BOTTOM = 120, 760
Y0, Y1 = 1200, 2650      # 纵向世界坐标范围
Z0, Z1 = -20, 230        # 高度范围


def px_y(wy: float) -> float:
    """世界 y 转水平像素。"""
    return LEFT + (wy - Y0) / (Y1 - Y0) * (RIGHT - LEFT)


def px_z(wz: float) -> float:
    """世界 z 转竖直像素，z 向上。"""
    return BOTTOM - (wz - Z0) / (Z1 - Z0) * (BOTTOM - TOP)


def box(d: ImageDraw.ImageDraw, x0: float, y0: float, z0: float,
        x1: float, y1: float, z1: float, fill, outline=None) -> None:
    """画一个 y-z 侧剖面矩形；x 方向不参与本图。"""
    d.rectangle([px_y(y0), px_z(z1), px_y(y1), px_z(z0)], fill=fill, outline=outline)


def main() -> int:
    route = json.loads(ROUTE.read_text(encoding="utf8"))
    vert = route["quest"]["vertical"]
    stairs = vert["stairs"]
    deck = vert["bounds"]
    img = Image.new("RGB", (W, H), (18, 22, 28))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 34)
    mid = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)
    small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 17)

    d.text((LEFT, 28), "R184 楼梯侧剖面：8 级踏步 + 两侧 40 高金属扶手", font=font, fill=(235, 240, 245))
    d.text((LEFT, 70), "按 route.json 世界坐标绘制；x 方向取台阶外缘，不表示中央 496 宽通行面", font=small, fill=(160, 175, 190))

    # 地面与台面
    d.line([(LEFT, px_z(0)), (RIGHT, px_z(0))], fill=(95, 105, 115), width=2)
    box(d, 0, deck[1], 120, 0, deck[3], 128, (78, 90, 100), (130, 145, 160))
    d.text((px_y(1920) + 10, px_z(150)), "台面顶 z=128 / 8 厚顶板", font=mid, fill=(170, 210, 235))
    # 台地东西侧已有 48 高护栏，剖面画成深蓝竖条
    box(d, 0, deck[1], 128, 0, deck[3], 176, (55, 95, 130), (110, 170, 220))
    d.text((px_y(1850), px_z(190)), "既有侧栏 +48", font=small, fill=(140, 200, 240))

    # 南、北两段楼梯：每级整宽实体，扶手贴在踏步外缘
    rail_color = (212, 166, 76)
    rail_edge = (255, 214, 130)
    for s in stairs:
        x0, y0, x1, y1, z = s
        box(d, 0, y0, 0, 0, y1, z, (118, 124, 130), (155, 162, 170))
        # 新扶手：踏步顶面到 +40，8 宽；侧剖面上是每级顶部一条 40 高竖条
        box(d, 0, y0, z, 0, y1, z + 40, rail_color, rail_edge)

    # 标注台阶方向与关键高度
    d.text((px_y(1280), px_z(-2) + 8), "南楼梯 8 级", font=mid, fill=(255, 205, 130))
    d.text((px_y(2304), px_z(-2) + 8), "北楼梯 8 级", font=mid, fill=(255, 205, 130))
    d.text((px_y(1225), px_z(205)), "每级 +15，扶手再 +40", font=small, fill=(240, 210, 150))

    # 中央通行净宽说明放在右上空白区，避开台面、刻度和楼梯标签
    d.text((1120, 106), "踏步总宽 512；两侧扶手各 8；", font=small, fill=(210, 220, 230))
    d.text((1120, 132), "中央净宽 496，不挡主走线。", font=small, fill=(150, 220, 170))
    d.text((1120, 158), "扶手底与踏步顶齐，不做悬空斜杆。", font=small, fill=(180, 190, 200))

    # 坐标刻度
    for wy in (1280, 1536, 2304, 2560):
        x = px_y(wy)
        d.line([(x, BOTTOM + 4), (x, BOTTOM + 18)], fill=(120, 130, 140))
        d.text((x - 26, BOTTOM + 20), str(wy), font=small, fill=(135, 145, 155))
    d.text((LEFT, BOTTOM + 48), "世界 y（北向增大）", font=small, fill=(135, 145, 155))
    d.text((LEFT, BOTTOM + 78), "依据：maze_route_shape.route.json / make_maze_alone.py 1494-1504 行", font=small, fill=(120, 130, 140))
    img.save(OUT)
    print(OUT, img.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
