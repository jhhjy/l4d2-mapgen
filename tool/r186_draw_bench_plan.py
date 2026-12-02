# -*- coding: utf-8 -*-
"""R186：用 PIL 画 skyscraper_c2 屋顶长椅的俯视/侧视静态验收图，不冒充游戏实拍。"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
OUT = ROOT / "reports" / "r186_skyscraper_c2_bench_plan.png"
FONT = r"C:\Windows\Fonts\msyh.ttc"

# 本轮校验得到的几何
CAM = (-2957.71, -151.32, 439.42)
BENCH = (-3029.032, -3008.829, -223.4, -176.6)  # x0,x1,y0,y1
WALL_X = (-3045, -3029)
PART_Y = (-461, -61)
SOUTH_Y = (-351, -335)
SOUTH_SEG = [(-3158, -3014), (-2902, -2758)]
FLOOR = (-3160, -2750, -460, 50)


def f(size: int):
    """按需加载微软雅黑，失败时退回默认字体。"""
    return ImageFont.truetype(FONT, size) if Path(FONT).exists() else ImageFont.load_default()


img = Image.new("RGB", (1600, 900), "white")
d = ImageDraw.Draw(img)
d.text((40, 20), "R186 skyscraper_c2 屋顶候工长椅静态布置（非游戏实拍）", fill="black", font=f(36))

# ---------- 左：俯视 ----------
d.text((50, 80), "俯视：分隔墙东面、默认镜头西向", fill="#222", font=f(25))
ox, oy = 1798, 160  # 把 x -3160~-2750 映射到 60~780，y 50~-460 映射到 100~712
sx, sy = 0.55, 1.2

def tx(x): return int(ox + x * sx)
def ty(y): return int(oy - y * sy)

# 地面
d.rectangle([tx(FLOOR[0]), ty(FLOOR[3]), tx(FLOOR[1]), ty(FLOOR[2])], fill="#ded9cd", outline="#666")
# 分隔墙与南墙
d.rectangle([tx(WALL_X[0]), ty(PART_Y[1]), tx(WALL_X[1]), ty(PART_Y[0])], fill="#8c8c8c", outline="#333")
for x0, x1 in SOUTH_SEG:
    d.rectangle([tx(x0), ty(SOUTH_Y[1]), tx(x1), ty(SOUTH_Y[0])], fill="#aaa", outline="#444")
# 长椅
d.rectangle([tx(BENCH[0]), ty(BENCH[3]), tx(BENCH[1]), ty(BENCH[2])], fill="#d47a2a", outline="#5a2d00", width=3)
d.text((tx((BENCH[0]+BENCH[1])/2)-22, ty((BENCH[2]+BENCH[3])/2)-12), "长椅", fill="white", font=f(22))
# 锥桶
cx, cy = tx(-3018), ty(-160)
d.ellipse([cx-9, cy-9, cx+9, cy+9], fill="#e05a2b", outline="#552")
d.text((cx-18, cy-40), "锥桶", fill="#333", font=f(18))
# 镜头和 90° 水平视锥（朝西）
px, py = tx(CAM[0]), ty(CAM[1])
d.ellipse([px-11, py-11, px+11, py+11], fill="#1f5fa8")
d.text((px+14, py-30), "默认镜头", fill="#1f5fa8", font=f(20))
for sign in (-1, 1):
    d.line([px, py, tx(CAM[0]-220), ty(CAM[1]+sign*220)], fill="#1f5fa8", width=2)
d.line([tx(-3160), ty(-151.32), tx(-2700), ty(-151.32)], fill="#1f5fa8", width=2)
d.text((tx(-3018.8)-20, ty(-200)-180), "长椅在左侧约 39°", fill="#7a3b00", font=f(22))
d.line([tx(-3018.8), ty(-200), tx(-3018.8)-35, ty(-200)-130], fill="#7a3b00", width=2)
d.text((50, 760), "单位：Source 单位；蓝线为水平 90° 视锥（默认 yaw=-179.64，朝西）", fill="#444", font=f(18))

# ---------- 右：侧视 x-z ----------
d.text((850, 80), "侧视：地面 z=376，长椅底 375.4、顶 404.5", fill="#222", font=f(25))
sx2, sy2 = 1.55, 2.05
bx, bz = 900, 730

def px2(x): return int(bx + (x + 3200) * sx2)
def pz(z): return int(bz - (z - 330) * sy2)

d.line([px2(-3200), pz(376), px2(-2850), pz(376)], fill="#7a6a4f", width=4)
d.rectangle([px2(WALL_X[0]), pz(544), px2(WALL_X[1]), pz(352)], fill="#8c8c8c", outline="#333")
d.rectangle([px2(BENCH[0]), pz(404.46), px2(BENCH[1]), pz(375.4)], fill="#d47a2a", outline="#5a2d00", width=3)
d.ellipse([px2(CAM[0])-10, pz(CAM[2])-10, px2(CAM[0])+10, pz(CAM[2])+10], fill="#1f5fa8")
d.text((px2(CAM[0])-140, pz(CAM[2])-30), "镜头 z=439.4", fill="#1f5fa8", font=f(18))
d.line([px2(CAM[0]), pz(CAM[2]), px2(BENCH[1]), pz(404.46)], fill="#1f5fa8", width=2)
d.text((px2(-3120), pz(398)), "长椅", fill="#5a2d00", font=f(20))
d.text((px2(-3170), pz(560)), "分隔墙", fill="#333", font=f(18))
d.text((850, 780), "俯视 pitch 49.18°：长椅顶 24.1° 已在画面上沿内，默认截图可见", fill="#444", font=f(18))

# 底部结论
d.text((40, 840), "背板理论贴墙 0.03；椅脚沉 0.6；默认截图已实拍可见。",
       fill="#333", font=f(21))
img.save(OUT)
print("SAVED", OUT, img.size)


