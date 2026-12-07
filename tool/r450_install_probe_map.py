# -*- coding: utf-8 -*-
"""r450_install_probe_map.py —— 把带探针的 BSP/NAV 装进游戏 maps 目录。

为什么要对齐：加 logic_script 只改实体块，几何未变，NAV 仍有效；
但 NAV 头 offset 12 记录 bsp_size，BSP 变长 104 B 后必须同步，
否则引擎按「NAV 与 BSP 不匹配」拒绝加载。复用 r438_align_nav.align_one，
只改那 4 个字节。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from r438_align_nav import align_one  # noqa: E402

ROOT = Path(r"D:\L4D2_Work\R449_stage")
GAME_MAPS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
MAP = "all15_wheat_r425w_c2_holes"


def main() -> int:
    """对齐并复制 BSP/NAV，打印最终体积。"""
    bsp = ROOT / f"{MAP}.bsp"
    nav = ROOT / f"{MAP}.nav"
    if not bsp.exists() or not nav.exists():
        print("BSP 或 NAV 缺失，拒绝安装")
        return 2

    info = align_one(bsp, nav)
    print("align:", info)

    GAME_MAPS.mkdir(parents=True, exist_ok=True)
    for src in (bsp, nav):
        dst = GAME_MAPS / src.name
        dst.write_bytes(src.read_bytes())
        print(f"installed {dst.name} {dst.stat().st_size:,} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
