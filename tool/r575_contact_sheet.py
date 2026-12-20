# -*- coding: utf-8 -*-
"""r575_contact_sheet.py —— 把 36 机位（6 站×6 向）分站拼成联络表，供人工目视判读。

用法：
  python tool/r575_contact_sheet.py --shots <shots/b1 目录> --plan <plan_r575_b1_smoke.json>
      --out-dir <preview 目录> --tile 640 --per-sheet 1
输出：每个站一张 3列×2行 联络表（前/左/后/右/上/下 或按 plan 的方向顺序），文件名 s1_<tag>.jpg
"""
from __future__ import annotations

import argparse
import glob
import os
import re
from collections import OrderedDict

from PIL import Image, ImageDraw

DIR_ORDER = ["前", "左", "后", "右", "上", "下"]
DIR_CODE = {"前": "f", "左": "l", "后": "b", "右": "r", "上": "u", "下": "d"}
# 【R582】dim 段允许下划线（如 R581_c1 / R582c1），用非贪婪 .+? 匹配到 _<方向码>_ 为止
PAT = re.compile(r"_shot_(.+?)_([flbrud])_(-?\d+\.?\d*)_(-?\d+\.?\d*)_(-?\d+\.?\d*)_(前|左|后|右|上|下)\.png$")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--tile", type=int, default=640)
    ap.add_argument("--per-sheet", type=int, default=1)
    a = ap.parse_args()

    import json
    plan = json.load(open(a.plan, encoding="utf-8"))
    # 原站点顺序 + 坐标→tag 映射（允许 0.6u 浮动）
    tags = []
    origin_map = []
    for c in plan["cameras"]:
        t = c["tag"]
        if t not in tags:
            tags.append(t)
        origin_map.append((t, c["origin"]))

    def tag_of(x, y, z):
        best, bd = None, 1e9
        for t, o in origin_map:
            d = abs(o[0] - x) + abs(o[1] - y) + abs(o[2] - z)
            if d < bd:
                best, bd = t, d
        return best if bd < 5 else "unknown"

    files = sorted(glob.glob(os.path.join(a.shots, "*.png")))
    by_tag = OrderedDict((t, {}) for t in tags)
    for p in files:
        m = PAT.search(os.path.basename(p))
        if not m:
            continue
        tag = tag_of(float(m.group(3)), float(m.group(4)), float(m.group(5)))
        if tag in by_tag:
            by_tag[tag][m.group(6)] = p

    os.makedirs(a.out_dir, exist_ok=True)
    tw, th = a.tile, round(a.tile * 9 / 16)
    made = []
    station_list = [(i + 1, t) for i, t in enumerate(tags) if by_tag[t]]
    # 每 per_sheet 个站拼一张长图
    for si in range(0, len(station_list), a.per_sheet):
        chunk = station_list[si:si + a.per_sheet]
        cols, rows = 3, 2 * len(chunk)
        sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 24))
        dr = ImageDraw.Draw(sheet)
        for k, (idx, t) in enumerate(chunk):
            for di, dname in enumerate(DIR_ORDER):
                p = by_tag[t].get(dname)
                if not p:
                    continue
                im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
                r, c = divmod(di, 3)
                x, y = c * tw, (k * 2 + r) * th
                sheet.paste(im, (x, y))
                dr.rectangle([x + 4, y + 4, x + 210, y + 30], fill=(0, 0, 0))
                dr.text((x + 10, y + 9), "S%d %s %s" % (idx, t, dname), fill=(255, 255, 255))
        name = "s%d_%s.jpg" % (chunk[0][0], "_".join(t for _, t in chunk))
        out = os.path.join(a.out_dir, name)
        sheet.save(out, quality=88)
        made.append((out, sheet.size))
    for out, size in made:
        print("CONTACT", size, out)


if __name__ == "__main__":
    main()