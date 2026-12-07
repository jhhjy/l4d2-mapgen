# -*- coding: utf-8 -*-
"""R429：island c1 出生机位复测（同一 BSP 连测两帧）。

背景：R427 已证明同一份 BSP 反复加载时亮度会摆动 ±8.5 点、裁剪只摆动 1.6 点，
所以单帧亮度不能当硬判据。本轮 0.72 整包 smoke 单帧是 131.8/8.13%，
需要再测两帧看亮度是否落在 0.72 探针（141.8/140.6）附近。
复用 r339_campaign_smoke.run_one 的启动/等图/截图链路，截图仍走 capture-game.ps1。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r339_campaign_smoke as smoke  # noqa: E402

MAP = "all15_island_r429i_c1"
SHOTS = Path(r"D:\L4D2_Work\shots")
TAG = "r429"


def main() -> int:
    ok = 0
    for idx in (1, 2):
        r = smoke.run_one(MAP, 24.0, SHOTS, TAG)
        src = r.get("screenshot")
        print(f"FRAME{idx} loaded={r.get('loaded')} bad={r.get('bad')} shot={src}")
        if src:
            dst = SHOTS / f"r429_c1_remeasure{idx}.png"
            shutil.copyfile(src["path"], dst)
            print("SAVED", dst, dst.stat().st_size)
            ok += 1
    print("FRAMES_OK", ok)
    return 0 if ok == 2 else 3


if __name__ == "__main__":
    raise SystemExit(main())
