# -*- coding: utf-8 -*-
"""R244：metro_c2 站台层俯视审计图。

只读 VMF，不编译、不启动游戏。
按刷面顶面高度与材质着色，重点显示 -768 沟底、-672 站台面、
-666 黄线，以及出生点/长椅位置，帮助判断空槽用途。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = ROOT / "maps" / "campaign" / "metro_c2.vmf"
OUT = ROOT / "reports" / "r244_metro_c2_platform_plan.png"

# 视野范围覆盖四组站台；每单位 0.12 像素，输出约 1100×1100。
SCALE = 0.12
X_MIN, X_MAX = -4600.0, 4600.0
Y_MIN, Y_MAX = -4600.0, 4600.0
W = int((X_MAX - X_MIN) * SCALE)
H = int((Y_MAX - Y_MIN) * SCALE)


def to_px(x: float, y: float) -> tuple[float, float]:
    # VMF 的 +Y 在上方；图像坐标向下增长。
    return ((x - X_MIN) * SCALE, (Y_MAX - y) * SCALE)


def color_for(mats: list[str], top_z: float) -> tuple[int, int, int, int]:
    joined = " ".join(mats).lower()
    if "parkingstripe" in joined:
        return (245, 196, 32, 255)  # 黄线/警示条
    if "metro_floor" in joined and top_z >= -680:
        return (174, 169, 151, 255)  # 站台面
    if "metro_floor" in joined:
        return (92, 90, 83, 255)  # 沟底
    if "metro_wall_tile" in joined:
        return (145, 149, 139, 210)
    if "city_asphalt" in joined:
        return (62, 62, 58, 255)
    if "metal" in joined:
        return (96, 108, 112, 230)
    if "roof" in joined or "facade" in joined:
        return (70, 74, 80, 220)
    return (120, 120, 110, 180)


def main() -> int:
    doc = vmf.VMF.parse(MAP)
    img = Image.new("RGBA", (W, H), (28, 30, 28, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # 只画站台层附近顶面：从沟底到黄线，避免高楼墙体遮住平面。
    rows = []
    for brush in doc.brushes:
        mn, mx = brush.get_bbox()
        if mx.z < -820 or mn.z > -640:
            continue
        area = max(0.0, (mx.x - mn.x) * (mx.y - mn.y))
        if area < 4000:
            continue
        mats = sorted({str(side.mat) for side in brush.sides})
        rows.append((area, mn, mx, mats))

    # 大面积先画，小面积后画，保证黄线浮在最上层。
    for area, mn, mx, mats in sorted(rows, key=lambda r: r[0], reverse=True):
        p0 = to_px(mn.x, mx.y)
        p1 = to_px(mx.x, mn.y)
        draw.rectangle([p0, p1], fill=color_for(mats, mx.z), outline=(30, 30, 26, 150))

    # 出生点与四组站台长椅。
    points = [
        ("SPAWN", -3724.56, 2796.69, (40, 210, 255, 255)),
        ("B1", -2900.0, 230.0, (250, 80, 70, 255)),
        ("B2", -2450.0, 230.0, (250, 80, 70, 255)),
        ("B3", -2050.0, 230.0, (250, 80, 70, 255)),
    ]
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
    except Exception:
        font = ImageFont.load_default()
    for label, x, y, color in points:
        px, py = to_px(x, y)
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=color, outline=(255, 255, 255, 255))
        draw.text((px + 8, py - 8), label, fill=color, font=font)

    # 坐标刻度。
    for x in range(-4000, 4001, 1000):
        px, _ = to_px(x, Y_MAX)
        draw.line([px, H - 18, px, H - 10], fill=(200, 200, 190, 255), width=1)
        draw.text((px + 2, H - 10), str(x), fill=(210, 210, 200, 255), font=font)
    for y in range(-4000, 4001, 1000):
        _, py = to_px(X_MIN, y)
        draw.line([8, py, 16, py], fill=(200, 200, 190, 255), width=1)
        draw.text((18, py - 7), str(y), fill=(210, 210, 200, 255), font=font)

    draw.text((12, 10), "metro_c2 platform plan  z(-820..-640)  scale 0.12 px/u", fill=(235, 235, 220, 255), font=font)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, quality=95)
    print("WROTE", OUT, img.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
