# -*- coding: utf-8 -*-
"""独立复算山顶地形高度，给 v6 手工摆树/石选点；不导入生成器，避免覆盖正式 VMF。"""
import math

PEAK = 1500.0
W = 4608.0
SEED = 20261124
PATHS = [
    {"name": "spawnpad", "x0": 2180, "x1": 2940, "y0": 0, "y1": 600, "z0": -16, "z1": -16, "axis": "flat"},
    {"name": "entry", "x0": 2260, "x1": 2940, "y0": 600, "y1": 1000, "z0": 0, "z1": 0, "axis": "flat"},
    {"name": "leg1", "x0": 2560, "x1": 4300, "y0": 700, "y1": 1000, "z0": 0, "z1": 300, "axis": "x"},
    {"name": "turn1", "x0": 4300, "x1": 4560, "y0": 700, "y1": 1600, "z0": 300, "z1": 300, "axis": "flat"},
    {"name": "leg2", "x0": 900, "x1": 4300, "y0": 1500, "y1": 1800, "z0": 600, "z1": 300, "axis": "x"},
    {"name": "turn2", "x0": 700, "x1": 1000, "y0": 1500, "y1": 2400, "z0": 600, "z1": 600, "axis": "flat"},
    {"name": "leg3", "x0": 900, "x1": 4300, "y0": 2300, "y1": 2600, "z0": 600, "z1": 900, "axis": "x"},
    {"name": "turn3", "x0": 4300, "x1": 4560, "y0": 2300, "y1": 3200, "z0": 900, "z1": 900, "axis": "flat"},
    {"name": "leg4", "x0": 900, "x1": 4300, "y0": 3100, "y1": 3400, "z0": 1200, "z1": 900, "axis": "x"},
    {"name": "turn4", "x0": 700, "x1": 1000, "y0": 3100, "y1": 4000, "z0": 1200, "z1": 1200, "axis": "flat"},
    {"name": "leg5", "x0": 900, "x1": 2200, "y0": 3900, "y1": 4200, "z0": 1200, "z1": 1500, "axis": "x"},
    {"name": "summit", "x0": 2150, "x1": 2920, "y0": 4000, "y1": 4560, "z0": PEAK, "z1": PEAK, "axis": "flat"},
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def region_z_at(p, x, y):
    if p["axis"] == "flat":
        return p["z0"]
    if p["axis"] == "x":
        t = clamp((x - p["x0"]) / float(p["x1"] - p["x0"]), 0.0, 1.0)
        return p["z0"] + (p["z1"] - p["z0"]) * t
    t = clamp((y - p["y0"]) / float(p["y1"] - p["y0"]), 0.0, 1.0)
    return p["z0"] + (p["z1"] - p["z0"]) * t


def rect_distance(p, x, y):
    dx = max(p["x0"] - x, 0.0, x - p["x1"])
    dy = max(p["y0"] - y, 0.0, y - p["y1"])
    return math.hypot(dx, dy)


def path_info(x, y, margin=220.0):
    best = None
    for p in PATHS:
        d = rect_distance(p, x, y)
        if d > margin:
            continue
        z = region_z_at(p, x, y)
        if best is None or d < best[0] - 1e-9:
            best = (d, z)
        elif abs(d - best[0]) <= 1e-9:
            best = (d, max(best[1], z))
    return best


def terrain_height(x, y):
    south = smoothstep(500, 4300, y)
    base = (PEAK + 40.0) * south
    base += 520.0 * math.exp(-(((x - 2560.0) / 1250.0) ** 2 + ((y - 4400.0) / 1200.0) ** 2))
    base += 190.0 * math.exp(-((x - 850.0) / 460.0) ** 2) * smoothstep(1300, 4200, y)
    base += 190.0 * math.exp(-((x - 4270.0) / 460.0) ** 2) * smoothstep(1300, 4200, y)
    base += 58.0 * math.sin(x / 175.0 + SEED % 17) * math.cos(y / 195.0)
    base += 26.0 * math.sin(x / 86.0 + 1.7) * math.sin(y / 107.0 + 0.4)
    edge = smoothstep(0, 700, min(x, y, W - x, W - y))
    base *= edge
    base = max(0.0, base)
    info = path_info(x, y, margin=220.0)
    if info is not None:
        d, pz = info
        target = pz - 64.0
        if base > target:
            if d <= 0.0:
                base = target
            else:
                base = target + (base - target) * smoothstep(0.0, 220.0, d)
    return base


CANDIDATES = [
    # 东侧坡面，避开 summit 可行走区 x<=2920
    ('tree', 3050, 4100), ('tree', 3120, 4240), ('tree', 3020, 4400),
    ('rock', 2990, 4170), ('rock', 3160, 4070), ('rock', 3070, 4320),
    # 西侧坡面，避开 summit 可行走区 x>=2150
    ('tree', 2000, 4250), ('tree', 1940, 4380), ('tree', 2080, 4490),
    ('rock', 2050, 4180), ('rock', 1910, 4260), ('rock', 2100, 4430),
    # 南侧近山顶的坡肩，避开 leg5 可行走区 y<=4200
    ('rock', 2080, 4260), ('tree', 2160, 4310),
]


for kind, x, y in CANDIDATES:
    z = terrain_height(x, y)
    d = path_info(x, y, margin=200.0)
    print(f'{kind:4s} ({x:4.0f},{y:4.0f}) z={z:7.1f} path_dist={d[0] if d else None}')
