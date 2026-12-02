"""把 BSP 的朝上表面画成俯视高度图，用来对比关卡布局，不导出地图资产。"""
from pathlib import Path
import math
import srctools.bsp as bsp
from PIL import Image, ImageDraw, ImageFont

MAPS = [
    ("pool1", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool1.bsp"),
    ("pool3", r"C:\Users\<user>\Downloads\map_refs\poolcore\maps\pool3.bsp"),
    ("min_m1", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m1.bsp"),
    ("min_m3", r"C:\Users\<user>\Downloads\map_refs\minimalist\maps\min_m3.bsp"),
    ("maze_ascent", r"maps\maze_ascent.bsp"),
]
OUT = Path(r"reports\ref_layouts")
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 1800
PAD = 60


def z_color(z, zmin, zmax):
    t = 0.0 if zmax <= zmin else (z - zmin) / (zmax - zmin)
    # 低处深蓝绿，中段土黄，高处冷白；只做高度判读。
    stops = [(0.0, (26, 52, 74)), (0.35, (92, 118, 96)),
             (0.7, (190, 170, 120)), (1.0, (238, 244, 250))]
    for i in range(len(stops) - 1):
        a, ca = stops[i]
        b, cb = stops[i + 1]
        if a <= t <= b:
            k = (t - a) / (b - a)
            return tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3))
    return stops[-1][1]


for name, path in MAPS:
    p = Path(path)
    if not p.exists():
        print("missing", path)
        continue
    m = bsp.BSP(path)
    verts = m.vertexes
    if not verts:
        continue
    xs = [v.x for v in verts]
    ys = [v.y for v in verts]
    zs = [v.z for v in verts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    zmin, zmax = min(zs), max(zs)
    spanx, spany = max(xmax - xmin, 1), max(ymax - ymin, 1)
    scale = (SIZE - PAD * 2) / max(spanx, spany)
    w = int(spanx * scale) + PAD * 2
    h = int(spany * scale) + PAD * 2
    img = Image.new("RGB", (w, h), (8, 10, 14))
    dr = ImageDraw.Draw(img)

    faces = []
    for f in m.faces:
        mat = f.texinfo._info.mat.lower() if f.texinfo and f.texinfo._info else ""
        if "toolsskybox" in mat or "nodraw" in mat or "toolsblack" in mat:
            continue
        n = f.plane.normal
        if n.z < 0.32:
            continue
        vs = [edge.a for edge in f.edges]
        if len(vs) < 3:
            continue
        avgz = sum(v.z for v in vs) / len(vs)
        faces.append((avgz, vs))
    faces.sort(key=lambda x: x[0])

    for avgz, vs in faces:
        pts = []
        for v in vs:
            px = PAD + (v.x - xmin) * scale
            py = h - PAD - (v.y - ymin) * scale
            pts.append((px, py))
        col = z_color(avgz, zmin, zmax)
        dr.polygon(pts, fill=col)

    # 1024 单位网格，方便读尺度
    step = 1024
    gx = math.ceil(xmin / step) * step
    while gx <= xmax:
        px = PAD + (gx - xmin) * scale
        dr.line([(px, PAD), (px, h - PAD)], fill=(70, 78, 88), width=1)
        dr.text((px + 3, PAD + 2), str(gx), fill=(160, 170, 180))
        gx += step
    gy = math.ceil(ymin / step) * step
    while gy <= ymax:
        py = h - PAD - (gy - ymin) * scale
        dr.line([(PAD, py), (w - PAD, py)], fill=(70, 78, 88), width=1)
        dr.text((PAD + 2, py + 1), str(gy), fill=(160, 170, 180))
        gy += step

    dr.rectangle([PAD, PAD, w - PAD, h - PAD], outline=(120, 130, 140), width=2)
    dr.text((PAD + 8, 12), f"{name}  x[{xmin:.0f},{xmax:.0f}] y[{ymin:.0f},{ymax:.0f}] z[{zmin:.0f},{zmax:.0f}]",
            fill=(230, 236, 244))
    out = OUT / f"{name}_topdown.png"
    img.save(out)
    print(out, img.size, "faces", len(faces))
