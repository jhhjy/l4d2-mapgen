# -*- coding: utf-8 -*-
# R565 外观量化统计：PIL 灰度直方图累积分位（门禁口径）
# 输出每张贴图的 mean / std / P5 / P50 / P95 / P5–P95 跨度，对照目标判据判 PASS/FAIL。
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

PREVIEW = Path(r"D:\L4D2_Work\_r565_mat\previews")

# 判据（主代理硬门禁）：P50 中位明度区间 + P5–P95 跨度下限
CRITERIA = {
    "brick":            {"p50": (110, 140), "span": 55},
    "facade_concrete":  {"p50": (140, 165), "span": 50},
    "roof":             {"p50": (70, 95),  "span": 45},
    "shopfront":        {"p50": (60, 85),  "span": 35},
    "window_glass":     {"p50": (55, 95),  "span": 50},
    "curtain_glass":    {"p50": (55, 95),  "span": 33},
}


def stats(img: Image.Image) -> dict:
    g = np.asarray(img.convert("L"), dtype=np.float32)
    flat = g.reshape(-1)
    p5, p50, p95 = np.percentile(flat, [5, 50, 95])
    return {
        "mean": round(float(flat.mean()), 1),
        "std": round(float(flat.std()), 1),
        "p5": round(float(p5), 1),
        "p50": round(float(p50), 1),
        "p95": round(float(p95), 1),
        "span": round(float(p95 - p5), 1),
    }


def evaluate(name: str, img: Image.Image) -> dict:
    s = stats(img)
    crit = CRITERIA.get(name)
    ok = True
    notes = []
    if crit:
        lo, hi = crit["p50"]
        if not (lo <= s["p50"] <= hi):
            ok = False
            notes.append(f"P50 {s['p50']} 不在 [{lo},{hi}]")
        if s["span"] < crit["span"]:
            ok = False
            notes.append(f"跨度 {s['span']} < {crit['span']}")
    s["pass"] = ok
    s["note"] = "; ".join(notes)
    return s


def main() -> None:
    names = sys.argv[1:] or list(CRITERIA.keys())
    report = {}
    all_ok = True
    for n in names:
        p = PREVIEW / f"{n}.png"
        if not p.exists():
            print(f"!! 缺预览 {p}")
            continue
        im = Image.open(p)
        s = evaluate(n, im)
        report[n] = s
        all_ok &= s["pass"]
        print(f"{n:20s} mean={s['mean']:5.1f} std={s['std']:4.1f} P5={s['p5']:5.1f} "
              f"P50={s['p50']:5.1f} P95={s['p95']:5.1f} span={s['span']:5.1f} "
              f"{'PASS' if s['pass'] else 'FAIL'} {s['note']}")
    out = Path(r"D:\L4D2_Work\repo\reports\r565_appearance_stats.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n总判:", "ALL PASS" if all_ok else "HAS FAIL")
    sys.exit(0 if all_ok else 2)


if __name__ == "__main__":
    main()
