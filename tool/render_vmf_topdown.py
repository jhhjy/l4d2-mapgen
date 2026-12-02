# 将 VMF 中的道路笔刷与建筑轮廓画成俯视图，用于检查路网结构。
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw
from srctools import VMF, Keyvalues


ROAD_MATS = ("asphalt", "blacktop", "roadcrosswalk", "farm_road", "farm_rut", "lane_mark")
BUILD_MATS = ("metalwall", "brick", "cinderwall", "urbanwall", "concrete_wall", "wood", "barn")


def main(map_path: str, out_path: str):
    vmf = VMF.parse(Keyvalues.parse(Path(map_path).read_text()))
    roads = []
    builds = []
    for brush in vmf.brushes:
        mats = " ".join(s.mat.lower() for s in brush.sides)
        box = brush.get_bbox()
        if box is None:
            continue
        min_v, max_v = box
        bb = (min_v.x, min_v.y, max_v.x, max_v.y)
        if any(m in mats for m in ROAD_MATS):
            roads.append(bb)
        elif any(m in mats for m in BUILD_MATS):
            builds.append(bb)

    if not roads and not builds:
        raise SystemExit("没有找到道路/建筑笔刷")

    all_boxes = roads + builds
    minx = min(b[0] for b in all_boxes)
    miny = min(b[1] for b in all_boxes)
    maxx = max(b[2] for b in all_boxes)
    maxy = max(b[3] for b in all_boxes)
    pad = 400
    minx -= pad; miny -= pad; maxx += pad; maxy += pad
    w = 1600
    h = int(w * (maxy - miny) / (maxx - minx))
    scale = w / (maxx - minx)

    def tx(x): return (x - minx) * scale
    def ty(y): return h - (y - miny) * scale

    img = Image.new("RGB", (w, h), (18, 20, 24))
    d = ImageDraw.Draw(img)
    for b in builds:
        d.rectangle([tx(b[0]), ty(b[3]), tx(b[2]), ty(b[1])], fill=(52, 56, 62), outline=(80, 86, 94))
    for b in roads:
        d.rectangle([tx(b[0]), ty(b[3]), tx(b[2]), ty(b[1])], fill=(188, 186, 176))
    for gx in range(int(minx // 1000) * 1000, int(maxx) + 1000, 1000):
        x = tx(gx)
        d.line([(x, 0), (x, h)], fill=(34, 38, 44))
    d.text((14, 12), f"{Path(map_path).stem}  roads={len(roads)} buildings={len(builds)}", fill=(230, 232, 238))
    img.save(out_path)
    print(f"saved {out_path} roads={len(roads)} buildings={len(builds)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
