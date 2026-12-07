# -*- coding: utf-8 -*-
"""【R423 M2-14】曝光统计：平均亮度、裁剪像素占比、近白像素占比。

口径对齐 R422 的 r422_exposure.json：每 4px 采样一次，避免 1280×720 全量遍历太慢。
- lum  ：像素三通道均值的全图平均（0–255）
- clip ：max(R,G,B) ≥ 245 的像素占比（过曝裁剪）
- near ：三通道均值 ≥ 235 的像素占比（近白）
"""

import json
import sys
from pathlib import Path

from PIL import Image


def measure(path: Path, step: int = 4) -> dict:
    """按 step 步长采样，返回一张图的曝光指标。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    n = 0                 # 采样点总数
    sum_avg = 0.0         # 三通道均值累加
    sum_max = 0.0         # 最大通道累加
    n_clip = 0            # 裁剪像素计数
    n_near = 0            # 近白像素计数
    for y in range(0, h, step):
        for x in range(0, w, step):
            r, g, b = px[x, y]
            avg = 0.299 * r + 0.587 * g + 0.114 * b   # Rec.601 亮度权重，与 R422 记录的 191.0 对齐（均值法只有 185.7）
            mx = r
            if g > mx:
                mx = g
            if b > mx:
                mx = b
            sum_avg += avg
            sum_max += mx
            n += 1
            if mx >= 245:
                n_clip += 1
            if avg >= 235:
                n_near += 1
    return {
        "file": path.name,
        "bytes": path.stat().st_size,
        "size": f"{w}x{h}",
        "samples": n,
        "lum": round(sum_avg / n, 1),
        "lum_max": round(sum_max / n, 1),
        "clip_pct": round(100.0 * n_clip / n, 2),
        "near_white_pct": round(100.0 * n_near / n, 2),
    }


def main(argv: list[str]) -> int:
    """命令行入口：python r423_exposure.py <图片...> [--out xx.json]"""
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    rows = []
    for a in argv:
        p = Path(a)
        if not p.exists():
            print("MISS", p)
            continue
        m = measure(p)
        rows.append(m)
        print(json.dumps(m, ensure_ascii=False))
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print("WROTE", out, out.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
