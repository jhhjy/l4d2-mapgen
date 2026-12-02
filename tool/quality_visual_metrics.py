# -*- coding: utf-8 -*-
"""质量 A/B 画面指标：亮度均值、对比度（灰度标准差）。
"""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageStat

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
RUN = ROOT / "reports" / "walk_run"
OUT = ROOT / "reports" / "quality_visual_metrics_20261124.json"

PAIRS = [
    ("skyscraper_c1", "before", RUN / "quality_c1_base_a.png"),
    ("skyscraper_c1", "after", RUN / "quality_after_c1_a.png"),
    ("island_c1", "before", RUN / "round38_i1_a.png"),
    ("island_c1", "after", RUN / "quality_after_i1_a.png"),
    ("metro_c1", "before", RUN / "round38_m1_a.png"),
    ("metro_c1", "after", RUN / "quality_after_m1_a.png"),
    ("wheat_c1", "before", RUN / "round38_wheat_a.png"),
    ("wheat_c1", "final_bad", RUN / "quality_after_wheat_a.png"),
    ("wheat_c1", "rollback", RUN / "quality_rollback_wheat_a.png"),
    ("metro_c3", "after", RUN / "quality_after_m3_a.png"),
    ("island_c2", "after", RUN / "quality_after_i2_a.png"),
]


def metrics(path: Path):
    im = Image.open(path).convert("L")
    st = ImageStat.Stat(im)
    return {
        "path": str(path),
        "size": list(im.size),
        "mean": round(st.mean[0], 1),
        "contrast_std": round(st.stddev[0], 1),
    }


def main():
    rows = [{"map": m, "stage": s, **metrics(p)} for m, s, p in PAIRS if p.exists()]
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    for r in rows:
        print(f"{r['map']:14s} {r['stage']:9s} mean={r['mean']} std={r['contrast_std']}")


if __name__ == "__main__":
    main()
