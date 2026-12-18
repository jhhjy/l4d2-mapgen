# -*- coding: utf-8 -*-
"""
实拍帧自动预筛（省人工判读时间）
作用：对一批实拍 PNG 先做机器判读，输出
  1) shots_screen.csv —— 每张的明度/暗部/过曝/贴墙/重复 指标与判定
  2) sheet_XX.png     —— 每页 12 张的缩略联系表（带文件名与判定色标）
判定口径（与既有门禁一致，不新增质量要求，只做筛选）：
  BLACK   平均明度 < 25 或暗部占比 > 0.85
  HOT     过曝（任一通道 ≥250）像素占比 > 0.25
  WALL    贴墙：画面中心 60% 区域的梯度能量低于整图 25% 分位（说明整片无结构、怼着墙面）
  DUP     与前一帧感知哈希（8x8 均值哈希）汉明距离 ≤ 4，视为同一画面重复
用法：
  python tool/r565_screen_shots.py <shots_dir> [--out <dir>] [--sheet 12]
"""
import os
import sys
import csv
import math
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def load_small(path, size=(256, 144)):
    """缩到小图做统计，速度快且足够判废"""
    im = Image.open(path).convert("RGB")
    return im, np.asarray(im.resize(size, Image.BILINEAR)).astype(np.float32)


def metrics(path):
    """单帧指标：明度、暗部、过曝、中心梯度（贴墙）、ahash（重复）"""
    full, a = load_small(path)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    mean = float(lum.mean())
    pdark = float((lum < 20).mean())
    phot = float((a.max(axis=2) >= 250).mean())
    # 梯度能量：贴墙画面几乎处处平坦，中心区域尤其没结构
    gy, gx = np.gradient(lum)
    g = np.sqrt(gx * gx + gy * gy)
    h, w = g.shape
    center = g[int(h * 0.2):int(h * 0.8), int(w * 0.2):int(w * 0.8)]
    g_all = float(g.mean()) + 1e-6
    g_center = float(center.mean())
    # 8x8 均值哈希，用于重复帧
    small = np.asarray(Image.fromarray(np.uint8(np.clip(lum, 0, 255))).resize((8, 8), Image.BILINEAR))
    ahash = (small > small.mean()).flatten()
    return dict(size=full.size, mean=mean, pdark=pdark, phot=phot,
                g_ratio=g_center / g_all, ahash=ahash)


def verdict(m, prev_hash):
    """按既有门禁口径给判定（只筛不判死，最终仍以主代理目检为准）"""
    if m["mean"] < 25 or m["pdark"] > 0.85:
        return "BLACK"
    if m["phot"] > 0.25:
        return "HOT"
    if m["g_ratio"] < 0.55:
        return "WALL"
    if prev_hash is not None and int(np.count_nonzero(m["ahash"] != prev_hash)) <= 4:
        return "DUP"
    return "OK"


def make_sheet(items, out_path, cols=3, tile=(420, 236)):
    """联系表：每页若干张，文件名与判定压在图上，便于快速扫读"""
    rows = math.ceil(len(items) / cols)
    W, H = tile[0] * cols, (tile[1] + 26) * rows
    sheet = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
    except Exception:
        font = ImageFont.load_default()
    for i, it in enumerate(items):
        r, c = divmod(i, cols)
        im = Image.open(it["path"]).convert("RGB").resize(tile, Image.BILINEAR)
        sheet.paste(im, (c * tile[0], r * (tile[1] + 26)))
        color = {"OK": (90, 200, 120), "BLACK": (230, 80, 80), "HOT": (240, 170, 60),
                 "WALL": (200, 120, 230), "DUP": (140, 140, 200)}[it["verdict"]]
        d.rectangle([c * tile[0], r * (tile[1] + 26) + tile[1], (c + 1) * tile[0], (r + 1) * (tile[1] + 26) - 2],
                    fill=(30, 30, 30))
        d.text((c * tile[0] + 6, r * (tile[1] + 26) + tile[1] + 4), f"{it['verdict']} {it['name'][:52]}",
               fill=color, font=font)
    sheet.save(out_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("--out", default="")
    ap.add_argument("--sheet", type=int, default=12)
    args = ap.parse_args()

    out = args.out or args.shots
    os.makedirs(out, exist_ok=True)
    files = sorted(f for f in os.listdir(args.shots) if f.lower().endswith(".png"))
    items = []
    prev = None
    for f in files:
        p = os.path.join(args.shots, f)
        m = metrics(p)
        v = verdict(m, prev)
        prev = m["ahash"]
        items.append(dict(name=f, path=p, verdict=v, **{k: m[k] for k in ("mean", "pdark", "phot", "g_ratio")}))

    csv_path = os.path.join(out, "shots_screen.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "verdict", "mean", "p_dark", "p_hot", "center_grad_ratio"])
        for it in items:
            w.writerow([it["name"], it["verdict"], round(it["mean"], 1),
                        round(it["pdark"], 3), round(it["phot"], 3), round(it["g_ratio"], 3)])

    n = max(1, args.sheet)
    for i in range(0, len(items), n):
        make_sheet(items[i:i + n], os.path.join(out, f"sheet_{i // n + 1:02d}.png"))

    stat = {}
    for it in items:
        stat[it["verdict"]] = stat.get(it["verdict"], 0) + 1
    print(f"总帧 {len(items)}： " + "  ".join(f"{k}={v}" for k, v in sorted(stat.items())))
    print(f"清单 {csv_path}；联系表 {math.ceil(len(items)/n)} 页（每页 {n} 张）")


if __name__ == "__main__":
    main()