"""对 526 条故事板逐格（每个采样帧）做色彩/明暗统计，筛出黄沙、枯草、荒野类地图。

故事板把视频等间隔抽成 100 帧/张（10×10），每格 480×270。本脚本逐格计算：
- warm：黄褐/土色占比（r 明显高于 b，且亮度不过暗）
- green：绿色植被占比
- sky：天空/高亮低饱和占比
- dark：暗部占比
- edge：边缘密度（用简化差分近似）
输出 references/bili/storyboard_metrics.json 与 CSV，供后续按分数排序。
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "references" / "bili"
INDEX = REF / "storyboards" / "index.json"
OUT_JSON = REF / "storyboard_metrics.json"
OUT_CSV = REF / "storyboard_metrics.csv"

GRID_X = 10
GRID_Y = 10
SAMPLE_W = 80
SAMPLE_H = 45


def cell_features(cell: Image.Image) -> tuple[float, float, float, float, float, float]:
    im = cell.convert("RGB").resize((SAMPLE_W, SAMPLE_H), Image.Resampling.BILINEAR)
    a = np.asarray(im, dtype=np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # 去掉底部 HUD 与顶部黑边：取中间 78% 高度、90% 宽度
    top, bottom = int(SAMPLE_H * 0.06), int(SAMPLE_H * 0.92)
    left, right = int(SAMPLE_W * 0.05), int(SAMPLE_W * 0.95)
    r, g, b, lum = r[top:bottom, left:right], g[top:bottom, left:right], b[top:bottom, left:right], lum[top:bottom, left:right]
    warm = ((r > b + 12) & (r > 55) & (lum > 45)).mean()
    green = ((g > r + 8) & (g > b + 6) & (lum > 25)).mean()
    sky = ((b >= r - 4) & (lum > 110)).mean()
    dark = (lum < 45).mean()
    # 简化边缘密度：水平/垂直梯度均值
    dx = np.abs(r[:, 1:] - r[:, :-1]) + np.abs(g[:, 1:] - g[:, :-1]) + np.abs(b[:, 1:] - b[:, :-1])
    dy = np.abs(r[1:, :] - r[:-1, :]) + np.abs(g[1:, :] - g[:-1, :]) + np.abs(b[1:, :] - b[:-1, :])
    edge = float(dx.mean() + dy.mean()) / 6.0
    return float(warm.mean()), float(green.mean()), float(sky.mean()), float(dark.mean()), float(lum.mean()), edge


def sheet_cells(sheet: Path):
    im = Image.open(sheet).convert("RGB")
    w, h = im.size
    cw, ch = w // GRID_X, h // GRID_Y
    for y in range(GRID_Y):
        for x in range(GRID_X):
            box = (x * cw, y * ch, (x + 1) * cw, (y + 1) * ch)
            yield im.crop(box)


def main() -> int:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    rows = []
    for i, (bvid, meta) in enumerate(index.items(), 1):
        vals = []
        for rel in meta.get("sheets", []):
            p = REF / rel.replace("\\", "/")
            if not p.exists():
                continue
            for cell in sheet_cells(p):
                vals.append(cell_features(cell))
        if not vals:
            continue
        arr = np.asarray(vals, dtype=np.float32)
        warm, green, sky, dark, lum, edge = arr.mean(axis=0)
        frames = len(vals)
        # 综合“干旱开阔”分：暖土多、绿少、暗少、亮度中高、边缘细节多
        score = warm * 2.0 - green * 1.2 - dark * 1.5 + (lum / 255.0) * 0.6 + min(edge / 20.0, 1.0) * 0.25
        rows.append({
            "bvid": bvid,
            "title": meta.get("title", ""),
            "duration": meta.get("duration", 0),
            "frames": frames,
            "warm": round(float(warm), 4),
            "green": round(float(green), 4),
            "sky": round(float(sky), 4),
            "dark": round(float(dark), 4),
            "lum": round(float(lum), 1),
            "edge": round(float(edge), 2),
            "score": round(float(score), 4),
        })
        if i % 25 == 0:
            print(f"processed {i}/{len(index)}")

    rows.sort(key=lambda r: (r["score"], r["warm"]), reverse=True)
    OUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        import csv
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"videos={len(rows)} frames={sum(r['frames'] for r in rows)}")
    for r in rows[:35]:
        print(f"{r['score']:6.3f} warm={r['warm']:.2f} green={r['green']:.2f} lum={r['lum']:.0f} dark={r['dark']:.2f} {r['bvid']} {r['title'][:46]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
