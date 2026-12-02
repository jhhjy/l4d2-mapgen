# -*- coding: utf-8 -*-
"""对第二十二批手工候选点做单点复检：贴地、包围盒、最近道具、LOS/FOV。"""
import math
from pathlib import Path
from plan_round7 import ROOT, BSP, existing_props, find_floor, fov_ok, line_of_sight, model_hull, solid_at

CAND = [
    # map, x, y, ref_z, model, model_yaw, camera, cam_yaw, target
    ("metro_c1", -1350, -950, -610, "models/props_interiors/hotel_cart.mdl", 90, (-1570,-1220,-610), 33, "m1_detail_hotelcart"),
    ("metro_c1", -1400, -980, -610, "models/props_interiors/hotel_cart.mdl", 90, (-1570,-1220,-610), 33, "m1_detail_hotelcart_alt"),
    ("metro_c2", -2450, 390, -610, "models/props_mall/mall_directory.mdl", 180, (-1950,350,-610), 180, "m2_detail_directory"),
    ("metro_c2", -2500, 380, -610, "models/props_mall/mall_directory.mdl", 180, (-1950,350,-610), 180, "m2_detail_directory_alt"),
    ("metro_c3", -2300, 250, -610, "models/props_interiors/drinking_fountain.mdl", 50, (-2050,470,-610), 200, "m3_detail_fountain"),
    ("metro_c3", -2200, 300, -610, "models/props_interiors/drinking_fountain.mdl", 60, (-2050,470,-610), 200, "m3_detail_fountain_alt"),
    ("metro_c3", -2150, 380, -610, "models/props_fairgrounds/metal_cart3.mdl", 40, (-2050,470,-610), 200, "m3_detail_metalcart"),
    ("skyscraper_c1", -1760, -1970, 596, "models/props/de_prodigy/pushcart.mdl", 200, (-2500,-2200,700), 19, "c1_detail_pushcart"),
    ("skyscraper_c1", -1780, -2000, 596, "models/props/de_prodigy/pushcart.mdl", 200, (-2500,-2200,700), 19, "c1_detail_pushcart_alt"),
    ("skyscraper_c1", -1830, -2200, 596, "models/props/de_prodigy/pushcart.mdl", 200, (-2500,-2200,700), 19, "c1_detail_pushcart_alt2"),
]

def rotated_half(hmin, hmax, yaw):
    hx = max(abs(hmin[0]), abs(hmax[0])); hy = max(abs(hmin[1]), abs(hmax[1]))
    t = math.radians(yaw); c, s = abs(math.cos(t)), abs(math.sin(t))
    return hx*c + hy*s, hx*s + hy*c

for mapname, x, y, refz, model, myaw, cam, cyaw, target in CAND:
    p = ROOT / "maps" / ("campaign" if mapname != "maze_alone" else "") / f"{mapname}.bsp"
    bsp = BSP(p); props = existing_props(p)
    floor = find_floor(bsp, x, y, refz+900, refz)
    print(f"=== {target} ({mapname}) ({x},{y}) yaw={myaw} ===")
    if not floor:
        print("  FAIL floor"); continue
    fz, mat = floor
    hmin, hmax = model_hull(model)
    z = fz - hmin[2] + 0.5
    hx, hy = rotated_half(hmin, hmax, myaw)
    bad = []
    for sx in (-1,0,1):
        for sy in (-1,0,1):
            for zz in (z+4, z+20):
                if solid_at(bsp, x+sx*hx, y+sy*hy, zz):
                    bad.append((sx,sy,zz))
    nearest = min(((math.hypot(px-x,py-y), pm, pz) for px,py,pz,pm,pc in props), key=lambda q:q[0])
    target3 = (x, y, z+20)
    los = line_of_sight(bsp, cam, target3)
    fov = fov_ok(cam, cyaw, target3)
    camd = math.dist(cam, target3)
    print(f"  floor={fz:.2f} mat={mat} z={z:.3f} hull=({hmin[0]:.2f},{hmin[1]:.2f},{hmin[2]:.2f})..({hmax[0]:.2f},{hmax[1]:.2f},{hmax[2]:.2f})")
    print(f"  rotated_half=({hx:.1f},{hy:.1f}) bad_solid={len(bad)} nearest={nearest[0]:.1f} {nearest[1]} z={nearest[2]:.2f} los={los} fov={fov} cam_dist={camd:.1f}")
