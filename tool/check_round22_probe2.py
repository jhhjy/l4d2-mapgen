# -*- coding: utf-8 -*-
"""复检 m1/m3/c1 的补充候选点。"""
import math
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at

CAND = [
    ("metro_c1", -1450, -950, -610, "models/props_interiors/hotel_cart.mdl", 90, (-1570,-1220,-610), 33),
    ("metro_c1", -1460, -950, -610, "models/props_interiors/hotel_cart.mdl", 90, (-1570,-1220,-610), 33),
    ("metro_c1", -1450, -950, -610, "models/props_interiors/hotel_cart.mdl", 0,  (-1570,-1220,-610), 33),
    ("metro_c3", -2200, 300, -610, "models/props_interiors/drinking_fountain.mdl", 60, (-2050,470,-610), 200),
    ("metro_c3", -2210, 300, -610, "models/props_interiors/drinking_fountain.mdl", 60, (-2050,470,-610), 200),
    ("metro_c3", -2200, 320, -610, "models/props_interiors/drinking_fountain.mdl", 60, (-2050,470,-610), 200),
    ("skyscraper_c1", -1740, -1900, 596, "models/props/de_prodigy/pushcart.mdl", 193, (-2500,-2200,700), 19),
    ("skyscraper_c1", -2060, -1900, 596, "models/props/de_prodigy/pushcart.mdl", 193, (-2500,-2200,700), 19),
    ("skyscraper_c1", -2060, -1900, 596, "models/props/de_prodigy/pushcart.mdl", 193, (-2200,-1800,700), 348),
    ("skyscraper_c1", -1870, -2240, 596, "models/props/de_prodigy/pushcart.mdl", 193, (-2400,-2200,650), 355),
]

def rotated_half(hmin, hmax, yaw):
    hx = max(abs(hmin[0]), abs(hmax[0])); hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw); c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx*c + hy*s, hx*s + hy*c

for mapname, x, y, refz, model, myaw, cam, cyaw in CAND:
    p = ROOT / "maps" / ("campaign" if mapname != "maze_alone" else "") / f"{mapname}.bsp"
    bsp = BSP(p); props = existing_props(p)
    floor = find_floor(bsp, x, y, refz+900, refz)
    print(f"=== {mapname} ({x},{y}) yaw={myaw} cam={cam}/{cyaw} ===")
    if not floor:
        print("  FAIL floor"); continue
    fz, mat = floor
    if abs(fz-refz) > 80:
        print(f"  REJECT floor {fz:.2f} ref {refz} mat={mat}")
        continue
    hmin, hmax = model_hull(model); z = fz - hmin[2] + 0.5
    hx, hy = rotated_half(hmin, hmax, myaw)
    bad = 0
    for sx in (-1,0,1):
        for sy in (-1,0,1):
            for zz in (z+4, z+20):
                if solid_at(bsp, x+sx*hx, y+sy*hy, zz): bad += 1
    nearest = min(((math.hypot(px-x,py-y), pm, pz) for px,py,pz,pm,pc in props), key=lambda q:q[0])
    target3 = (x, y, z+20); los = line_of_sight(bsp, cam, target3); fov = fov_ok(cam, cyaw, target3)
    print(f"  floor={fz:.2f} z={z:.3f} half=({hx:.1f},{hy:.1f}) bad={bad} nearest={nearest[0]:.1f} {nearest[1]} los={los} fov={fov} camd={math.dist(cam,target3):.1f}")
