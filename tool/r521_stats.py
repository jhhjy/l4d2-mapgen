# -*- coding: utf-8 -*-
"""
r521_stats.py —— 截图机械统计（主代理自用，取代腿H 里写死文件名的 analyze_stats.py）

输出每张图：
  mean / std / p99        灰度分布（判"是否够亮/是否死黑"）
  colors_q32              量化到 32 级灰度后还剩多少种取值（判"整面纯色"：太少=一片平）
  top1_share              出现最多的那一种量化灰度占比（判"整面纯红/纯色块"）
  edge_ratio              相邻像素灰度差 >8 的边占比（判"有没有砖缝/结构细节"）

用法：
  py -3 r521_stats.py <图或目录> [-o out.json]
"""
import sys, os, json, argparse

try:
    from PIL import Image
except ImportError:
    print("NO_PIL")
    sys.exit(3)


def stats(path):
    im = Image.open(path).convert("L")
    w, h = im.size
    px = list(im.getdata())
    n = len(px)
    mean = sum(px) / n
    var = sum((p - mean) ** 2 for p in px) / n
    s = sorted(px)
    p99 = s[int(n * 0.99)]
    q = [p >> 3 for p in px]                       # 32 级量化
    hist = {}
    for v in q:
        hist[v] = hist.get(v, 0) + 1
    top1 = max(hist.values()) / n
    # 边占比：横向差分
    edges = 0
    for y in range(h):
        row = px[y * w:(y + 1) * w]
        for x in range(1, w):
            if abs(row[x] - row[x - 1]) > 8:
                edges += 1
    edge_ratio = edges / (h * (w - 1)) if h > 0 and w > 1 else 0.0
    return {
        "file": os.path.basename(path),
        "w": w, "h": h,
        "mean": round(mean, 1),
        "std": round(var ** 0.5, 1),
        "p99": p99,
        "colors_q32": len(hist),
        "top1_share": round(top1, 4),
        "edge_ratio": round(edge_ratio, 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("-o", "--out", default="")
    a = ap.parse_args()

    files = []
    if os.path.isdir(a.target):
        for f in sorted(os.listdir(a.target)):
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".tga")):
                files.append(os.path.join(a.target, f))
    else:
        files = [a.target]

    rows = [stats(f) for f in files]
    for r in rows:
        print("%-34s mean=%6.1f std=%5.1f p99=%3d q32=%3d top1=%5.2f%% edge=%5.2f%%" %
              (r["file"], r["mean"], r["std"], r["p99"], r["colors_q32"],
               r["top1_share"] * 100, r["edge_ratio"] * 100))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump({"target": a.target, "rows": rows}, fh, ensure_ascii=False, indent=1)
        print("WROTE", a.out)


if __name__ == "__main__":
    main()
