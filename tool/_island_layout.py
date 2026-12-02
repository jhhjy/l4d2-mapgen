# -*- coding: utf-8 -*-
# island_c3 布局示意图：把 JSON 地形、路线、灯塔/码头/救生艇、起点/终点安全屋画在一张图上。
# 说明：这是“设计布局图”，不是游戏内实机截图；用于核对灯塔是否真正压在路线终点朝海一侧。
import json, os, math, re
from PIL import Image, ImageDraw, ImageFont

WS = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
JSON = os.path.join(WS, "maps", "campaign", "island_c3.json")
VMF = os.path.join(WS, "maps", "campaign", "island_c3.vmf")
OUT = os.path.join(WS, "reports", "walk_run", "island_c3_layout.png")

with open(JSON, "r", encoding="utf-8") as f:
    meta = json.load(f)

b = meta["bounds"]
x0, y0, x1, y1 = b["x0"], b["y0"], b["x1"], b["y1"]
W = H = 1800
PAD = 70
sx = (W - PAD * 2) / (x1 - x0)
sy = (H - PAD * 2) / (y1 - y0)

def px(x, y):
    return (PAD + (x - x0) * sx, PAD + (y1 - y) * sy)

def fmt_m(v):
    return f"{v / 39.3700787:.1f}m"

img = Image.new("RGB", (W, H), (18, 56, 88))
d = ImageDraw.Draw(img)
font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 26)
font_s = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
font_b = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 42)

# 海水底纹
for yy in range(0, H, 24):
    d.line((0, yy, W, yy), fill=(22, 66, 100), width=1)

# 岛缘：生成器的海岛地形只铺到 TRECT（约 ±3220），0.95 岛缘之外是海面。
ISLAND_R = 3220.0 * 0.95

# 地形格：以 JSON 的 26x26 高度场填色；低于海平面 8u 的格子保持海水
ter = meta["terrain"]
nx, ny = ter["nx"], ter["ny"]
cellw = (x1 - x0) / nx
cellh = (y1 - y0) / ny
for iy in range(ny):
    for ix in range(nx):
        h = ter["heights"][iy][ix]
        cx = x0 + (ix + 0.5) * cellw
        cy = y0 + (iy + 0.5) * cellh
        if math.hypot(cx, cy) > ISLAND_R:
            continue
        p0 = px(cx - cellw / 2, cy + cellh / 2)
        p1 = px(cx + cellw / 2, cy - cellh / 2)
        if h <= 8:
            continue
        if h < 180:
            col = (84, 132, 76)
        elif h < 420:
            col = (112, 142, 82)
        elif h < 700:
            col = (138, 132, 96)
        else:
            col = (158, 148, 128)
        d.rectangle((p0[0], p0[1], p1[0], p1[1]), fill=col)

route = [(float(p[0]), float(p[1])) for p in meta["route"]]
# 路线带
rr = [(px(x, y)) for x, y in route]
d.line(rr, fill=(244, 226, 164), width=10, joint="curve")
for p in rr:
    d.ellipse((p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6), fill=(255, 244, 200))

def mark(x, y, color, r=8):
    p = px(x, y)
    d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=color, width=3)

# 从 VMF 里读出关键实体坐标
def find_origin(target):
    txt = open(VMF, "r", encoding="utf-8", errors="ignore").read()
    m = re.search(r'"targetname"\s+"' + re.escape(target) + r'"[\s\S]{0,240}?"origin"\s+"([^"]+)"', txt)
    if not m:
        return None
    return [float(v) for v in m.group(1).split()]

lh = find_origin("island_lighthouse_light")
boat = find_origin("TruckProp")
gen = None
radio = None
try:
    txt = open(VMF, "r", encoding="utf-8", errors="ignore").read()
    m = re.search(r'"model"\s+"models/props_unique/generator_switch_01.mdl"[\s\S]{0,160}?"origin"\s+"([^"]+)"', txt)
    if m: gen = [float(v) for v in m.group(1).split()]
    m = re.search(r'"model"\s+"models/props/terror/hamradio.mdl"[\s\S]{0,160}?"origin"\s+"([^"]+)"', txt)
    if m: radio = [float(v) for v in m.group(1).split()]
except Exception:
    pass

# 灯塔、码头、救生艇
if lh:
    p = px(lh[0], lh[1])
    d.ellipse((p[0] - 24, p[1] - 24, p[0] + 24, p[1] + 24), fill=(238, 230, 190), outline=(60, 50, 40), width=3)
    d.line((p[0], p[1] - 24, p[0], p[1] - 95), fill=(250, 240, 200), width=8)
    d.line((p[0] - 18, p[1] - 95, p[0] + 18, p[1] - 95), fill=(250, 240, 200), width=6)
    d.text((p[0] + 30, p[1] - 52), "灯塔", font=font, fill=(255, 245, 205))
if lh and boat:
    d.line([px(lh[0], lh[1]), px(boat[0], boat[1])], fill=(146, 104, 68), width=9)
    p = px(boat[0], boat[1])
    d.polygon([(p[0], p[1] - 16), (p[0] + 18, p[1] + 10), (p[0] - 18, p[1] + 10)], fill=(120, 190, 230), outline=(240, 245, 250))
    d.text((p[0] + 24, p[1] + 6), "救生艇", font=font_s, fill=(210, 240, 255))

# 起点/终点安全屋
start = route[0]; end = route[-1]
for (x, y, label, col) in [(start[0], start[1], "起点安全屋", (245, 210, 110)),
                           (end[0], end[1], "终点安全屋", (245, 210, 110))]:
    p = px(x, y)
    d.rectangle((p[0] - 12, p[1] - 12, p[0] + 12, p[1] + 12), fill=col, outline=(40, 40, 40))
    d.text((p[0] + 18, p[1] - 10), label, font=font_s, fill=(255, 240, 190))

if gen:
    mark(gen[0], gen[1], (200, 80, 60), 10)
    d.text((px(gen[0], gen[1])[0] + 16, px(gen[0], gen[1])[1] + 6), "发电机", font=font_s, fill=(255, 220, 210))
if radio:
    mark(radio[0], radio[1], (190, 160, 255), 10)
    d.text((px(radio[0], radio[1])[0] + 16, px(radio[0], radio[1])[1] + 6), "电台", font=font_s, fill=(230, 220, 255))

# 距离标注
if lh:
    d.text((30, 26), "island_c3「灯塔终局」布局示意（非实机截图）", font=font_b, fill=(245, 248, 250))
    d.text((30, 84), f"路线终点 ({fmt_m(end[0])}, {fmt_m(end[1])})  →  灯塔 ({fmt_m(lh[0])}, {fmt_m(lh[1])})", font=font, fill=(215, 230, 240))
    dist = math.hypot(lh[0] - end[0], lh[1] - end[1]) / 39.3700787
    d.text((30, 122), f"终点到灯塔约 {dist:.1f} m；灯塔到救生艇约 {math.hypot(boat[0]-lh[0], boat[1]-lh[1])/39.3700787:.1f} m", font=font_s, fill=(190, 215, 230))

# 比例尺 50m
p0 = px(0, 0)
d.line((40, H - 50, 40 + 50 * 39.3700787 * sx, H - 50), fill=(240, 240, 240), width=4)
d.text((40, H - 78), "50 m", font=font_s, fill=(240, 240, 240))
# 指北
d.line((W - 70, 80, W - 70, 140), fill=(240, 240, 240), width=3)
d.polygon([(W - 70, 76), (W - 78, 94), (W - 62, 94)], fill=(240, 240, 240))
d.text((W - 78, 146), "N", font=font, fill=(240, 240, 240))

img.save(OUT, "PNG")
print(OUT)
