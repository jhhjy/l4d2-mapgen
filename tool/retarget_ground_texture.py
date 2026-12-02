"""把 BSP 里指定的世界贴图名批量换成另一张（只改材质索引，不重烘 lightmap）。

用途：麦田外围现在大量使用 `nature/ground_grass02`，在黄沙白昼里偏绿。
先做 c1 的 A/B：换成游戏自带的 `nature/grasswithered00`，看是否更接近枯草地面。
说明：
- 只改 BSP 的 TEXDATA 字符串，不动面、UV、lightmap、实体和 nav。
- 保存前自动备份；新材质必须是游戏里已存在的 VMT，否则会紫黑格。
"""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path

import srctools.bsp as bsp_mod


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bsp", help="要修改的 BSP 路径")
    ap.add_argument("old", help="旧材质名，例如 nature/ground_grass02")
    ap.add_argument("new", help="新材质名，例如 nature/grasswithered00")
    ap.add_argument("--dry-run", action="store_true", help="只统计，不写文件")
    args = ap.parse_args()

    path = Path(args.bsp)
    bsp = bsp_mod.BSP(str(path))
    names = bsp.textures
    hits = [i for i, name in enumerate(names) if name.lower() == args.old.lower()]
    print(f"{path.name}: textures={len(names)} hits({args.old})={len(hits)}")
    if not hits:
        return 1
    if args.dry_run:
        return 0

    # 先备份原图，防止材质替换后出现紫黑格时无法回退。
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = path.with_suffix(path.suffix + f".bak-r58-{stamp}")
    shutil.copy2(path, bak)
    print("backup:", bak.name)

    for i in hits:
        names[i] = args.new
    bsp.save(str(path))
    print(f"written: {path} {path.stat().st_size} B, replaced={len(hits)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
