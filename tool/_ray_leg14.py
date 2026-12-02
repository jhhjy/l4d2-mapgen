# -*- coding: utf-8 -*-
"""BSP 三角面屏幕射线：确认 leg14 紫色竖缝命中的第一个面是什么材质。"""
import math
from srctools.bsp import BSP
from srctools.math import Vec

BSP_PATH = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\maze_ascent.bsp'


def build_tris(bsp):
    tris = []
    for fi, f in enumerate(bsp.faces):
        pts = [e.a for e in f.edges]
        # 去重保持顺序
        clean = []
        for p in pts:
            if not clean or (p - clean[-1]).len_sq() > 1e-10:
                clean.append(p)
        if len(clean) < 3:
            continue
        mat = f.texinfo.mat
        for i in range(1, len(clean) - 1):
            tris.append((clean[0], clean[i], clean[i + 1], mat, fi, f.hammer_id))
    return tris


def ray_tri(o, d, a, b, c, eps=1e-6):
    e1 = b - a
    e2 = c - a
    h = d.cross(e2)
    det = e1.dot(h)
    if abs(det) < eps:
        return None
    inv = 1.0 / det
    s = o - a
    u = s.dot(h) * inv
    if u < -1e-5 or u > 1.0 + 1e-5:
        return None
    q = s.cross(e1)
    v = d.dot(q) * inv
    if v < -1e-5 or u + v > 1.0 + 1e-5:
        return None
    t = e2.dot(q) * inv
    if t <= 0.01:
        return None
    return t


def cast(o, d, tris):
    best = None
    for a, b, c, mat, fi, hid in tris:
        t = ray_tri(o, d, a, b, c)
        if t is not None and (best is None or t < best[0]):
            best = (t, mat, fi, hid, a, b, c)
    return best


def view_dir(yaw_deg, pitch_deg):
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    f = Vec(math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch))
    # Source: 右方向 = forward × up? 对 yaw=0(东) 右为南 (0,-1,0)
    r = Vec(math.sin(yaw), -math.cos(yaw), 0)
    u = Vec(0, 0, 1)
    return f, r, u


def screen_ray(o, yaw, pitch, sx, sy, w=640, h=360, hfov=90.0):
    f, r, u = view_dir(yaw, pitch)
    ndc_x = (sx - w / 2.0) / (w / 2.0)
    ndc_y = (h / 2.0 - sy) / (h / 2.0)
    tan_h = math.tan(math.radians(hfov / 2.0))
    tan_v = tan_h * h / w
    d = (f + r * (ndc_x * tan_h) + u * (ndc_y * tan_v)).norm()
    return d


def main():
    b = BSP(BSP_PATH)
    tris = build_tris(b)
    print('triangles', len(tris), 'faces', len(b.faces))
    cams = [
        ('leg14_2125_4083_E', 2125.0, 4083.0, 1545.0, 0.0, 0.0),
        ('leg15_2125_4160_E', 2125.0, 4160.0, 1545.0, 0.0, 0.0),
        ('safe_2500_4200_N', 2500.0, 4200.0, 1562.0, 90.0, 0.0),
        ('safe_2500_4230_N', 2500.0, 4230.0, 1562.0, 90.0, 0.0),
        ('safe_2500_4230_E', 2500.0, 4230.0, 1562.0, 0.0, 0.0),
    ]
    for name, x, y, z, yaw, pitch in cams:
        print('\n==', name, '==')
        o = Vec(x, y, z)
        for sx in (240, 250, 255, 260, 265, 270, 280, 300):
            d = screen_ray(o, yaw, pitch, sx, 180)
            hit = cast(o, d, tris)
            if not hit:
                print(f'x={sx}: MISS')
                continue
            t, mat, fi, hid, a, b2, c = hit
            p = o + d * t
            print(f'x={sx}: t={t:.1f} p=({p.x:.1f},{p.y:.1f},{p.z:.1f}) mat={mat} face={fi} hammer={hid}')
    print('\n== vertical strip at camera leg14 x=260 ==')
    o = Vec(2125.0, 4083.0, 1545.0)
    for sy in (60, 100, 140, 180, 220, 260, 300):
        d = screen_ray(o, 0.0, 0.0, 260, sy)
        hit = cast(o, d, tris)
        if not hit:
            print(f'y={sy}: MISS')
            continue
        t, mat, fi, hid, a, b2, c = hit
        p = o + d * t
        print(f'y={sy}: t={t:.1f} p=({p.x:.1f},{p.y:.1f},{p.z:.1f}) mat={mat} face={fi} hammer={hid}')


if __name__ == '__main__':
    main()
