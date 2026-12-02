# R179：把 route.json 画成俯视关卡路线图，检查主路/支路/路障是否形成取物闭环
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = os.environ.get("R179_MAP", "maze_route_test")
OUT = os.environ.get("R179_OUT", "r181_route_plan.png")
route = json.loads((ROOT / "maps" / f"{MAP}.route.json").read_text(encoding="utf8"))
N = route["grid"]["N"]
CELL = route["grid"]["CELL"]
S = 64          # 每格像素
M = 70          # 页边距
W = N * S + M * 2
img = Image.new("RGB", (W, W), (18, 22, 28))
d = ImageDraw.Draw(img)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22)
small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)

def xy(i, j):
    """网格坐标转图片坐标；j 向上，所以 y 要翻转。"""
    return M + i * S + S / 2, M + (N - 1 - j) * S + S / 2

# 底图：所有开放边画成走廊；未开放边不画，形成墙体负形
edges = {tuple(e) for e in route["cells"]["edges"]}
for a, b in edges:
    ai, aj = a % N, a // N
    bi, bj = b % N, b // N
    d.line([xy(ai, aj), xy(bi, bj)], fill=(72, 80, 90), width=30)
# 垂直台地：先铺半透明蓝色台面，再画南北两端楼梯条，最后主路覆盖在上面。
# 坐标换算和网格一致：world -> cell -> 像素，j 轴向上所以 y 翻转。
vert = route["quest"].get("vertical", {})
if vert.get("on"):
    x0, y0, x1, y1, z = vert["bounds"]
    def wpx(wx, wy):
        return (M + (wx - route["grid"]["X0"]) / CELL * S,
                M + (N - (wy - route["grid"]["Y0"]) / CELL) * S)
    dx0, dy1 = wpx(x0, y1)
    dx1, dy0 = wpx(x1, y0)
    d.rectangle([dx0, dy1, dx1, dy0], fill=(35, 84, 132), outline=(92, 170, 235), width=2)
    for sx0, sy0, sx1, sy1, sz in vert.get("stairs", []):
        px0, py1 = wpx(sx0, sy1)
        px1, py0 = wpx(sx1, sy0)
        d.rectangle([px0, py1, px1, py0], fill=(205, 120, 48), outline=(255, 190, 105), width=1)
    # 台地四角支撑柱：平面图上看不到立柱高度，用四个灰方块标柱位。
    _col, _pad = 24, 24
    for _cx in (x0 + _pad + _col / 2, x1 - _pad - _col / 2):
        for _cy in (y0 + _pad + _col / 2, y1 - _pad - _col / 2):
            px, py = wpx(_cx, _cy)
            d.rectangle([px - 5, py - 5, px + 5, py + 5], fill=(190, 200, 210),
                        outline=(80, 90, 100), width=1)
    d.text((dx0 + 8, dy1 + 8), f"台地 {z} 高", font=small, fill=(150, 215, 255))

# 主路：亮蓝覆盖，标出玩家必须经过的骨架
path = [tuple(c) for c in route["quest"]["pathCells"]]
for a, b in zip(path, path[1:]):
    d.line([xy(*a), xy(*b)], fill=(64, 150, 255), width=12)
# 错位单闸：每格封住约 126，只在一侧留 82 缺口；前后缺口左右相反
# 颜色按 gateKinds 区分：橙=烧木闸，红=定时爆破闸，灰红=普通混凝土闸
gate_meta = {g["index"]: g for g in route["quest"].get("gateKinds", [])}
for gate_no, (i, j) in enumerate(route["quest"]["obstacles"]):
    cx, cy = xy(i, j)
    # 判断前后方向：主路在该格是纵向还是横向
    k = path.index((i, j))
    vertical = path[k - 1][1] != path[k + 1][1]
    gap = 82 / CELL * S          # 缺口像素
    half = (208 / CELL * S) / 2  # 走廊内半宽像素
    gap_left = gate_no % 2 == 0
    kind = gate_meta.get(gate_no, {}).get("kind", "concrete")
    color = (235, 140, 45) if kind == "fire_wood" else ((225, 55, 45) if kind == "timed_blast" else (150, 110, 100))
    if vertical:
        if gap_left:
            x0, x1 = cx - (half - gap), cx + half
        else:
            x0, x1 = cx - half, cx + (half - gap)
        d.rectangle([x0, cy - 6, x1, cy + 6], fill=color)
        label = "烧" if kind == "fire_wood" else ("爆" if kind == "timed_blast" else "混")
        d.text((cx + half + 8, cy - 12), label, font=small, fill=color)
    else:
        if gap_left:
            y0, y1 = cy - (half - gap), cy + half
        else:
            y0, y1 = cy - half, cy + (half - gap)
        d.rectangle([cx - 6, y0, cx + 6, y1], fill=color)
        label = "烧" if kind == "fire_wood" else ("爆" if kind == "timed_blast" else "混")
        d.text((cx + 12, y0), label, font=small, fill=color)
# 三桶油：黄点 + 编号
for idx, (i, j) in enumerate(route["quest"]["branchCans"], 1):
    cx, cy = xy(i, j)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(255, 205, 60), outline=(20, 20, 20), width=3)
    d.text((cx + 18, cy - 12), f"油 {idx}", font=small, fill=(255, 225, 130))
# 出生 / 出口
for label, cell, color in (("出生", (route["cells"]["spawnCell"][0], route["cells"]["spawnCell"][1]), (90, 220, 130)),
                           ("出口", (route["cells"]["exitCell"][0], route["cells"]["exitCell"][1]), (100, 200, 235))):
    cx, cy = xy(*cell)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=color, outline=(255, 255, 255), width=3)
    d.text((cx - 18, cy + 22), label, font=small, fill=color)
# 标题与图例
d.text((M, 16), f"R182 折返主路 + 128 高台地 S 形台面 · {MAP}", font=font, fill=(235, 240, 245))
d.text((M, W - 44), "蓝=主路/台面  黄=支路油桶  橙=烧木闸  红=爆破闸  棕=楼梯  绿=出生  青=出口", font=small, fill=(170, 180, 190))
d.text((M, W - 24), "白方块=台地四角落地支撑柱（24×24 钢柱，柱脚 z0，柱顶顶到顶板底）", font=small, fill=(170, 180, 190))
img.save(ROOT / "reports" / OUT)
print(ROOT / "reports" / OUT, img.size)
