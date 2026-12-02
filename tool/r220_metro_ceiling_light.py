# -*- coding: utf-8 -*-
"""R220：给 metro_c1 直接写入吸顶灯模型与 light_dynamic，不重编地图。

只在 BSP entity lump 里追加实体，保留 lightmap、cubemap、静态道具与 NAV。
每组灯 = 1 个 ceiling_light001 动态模型 + 1 个向下的 light_dynamic。
"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from srctools.bsp import BSP as BSPFile
from srctools.vmf import Entity

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c1.bsp"

# 选点：出生区、沙发区、安保台、中央长椅、东侧长椅、西侧花池
ANCHORS = [
    (984.0, 4262.0, -574.0, "security"),
    (2101.0, 4108.0, -574.0, "display"),
    (2540.0, 4167.0, -574.0, "chairlobby"),
    (-2073.0, 2703.0, -574.0, "side_table"),
    (-1709.0, 2769.0, -574.0, "ac_unit"),
    (-1159.0, -1425.0, -468.0, "bench001"),
    (1450.0, 1680.0, -468.0, "jazz"),
]
CEIL_Z = -450.0


def main() -> None:
    """追加灯组并保存，重复执行时跳过。"""
    bsp = BSPFile(BSP_PATH)
    vmf = bsp.ents
    existing = {e["targetname"] for e in vmf.entities if "targetname" in e}
    ids = [int(e["id"]) for e in vmf.entities if str(e["id"]).isdigit()]
    base = max(ids) + 10 if ids else 9000
    added = 0
    for i, (x, y, ceil_z, tag) in enumerate(ANCHORS):
        name = f"r220_ceiling_{tag}"
        if name in existing:
            continue
        # 吸顶灯模型：与地图现有 4 盏同款，原点贴在 -450 天花高度
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i * 2),
            "classname": "prop_dynamic",
            "targetname": name,
            "model": "models/props_urban/ceiling_light001.mdl",
            "origin": f"{x:.1f} {y:.1f} {ceil_z - 2:.1f}",
            "angles": "0 0 0",
            "solid": "0",
            "skin": "0",
            "fadedist": "2200",
        }))
        # 动态光：不烘焙，直接照亮附近墙面与玩家
        vmf.entities.append(Entity(vmf, {
            "id": str(base + i * 2 + 1),
            "classname": "light_dynamic",
            "targetname": name + "_light",
            "origin": f"{x:.1f} {y:.1f} {ceil_z - 8:.1f}",
            "angles": "0 0 0",
            "pitch": "-90",
            "_light": "255 236 210 200",
            "_distance": "420",
            "brightness": "2.2",
            "spotlight_radius": "96",
            "style": "0",
        }))
        added += 1
    if not added:
        print("SKIP: 6 组灯已存在")
        return
    bak = BSP_PATH.with_suffix(".bsp.bak-r220-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(BSP_PATH, bak)
    bsp.save(BSP_PATH)
    print(f"OK added={added} bytes={BSP_PATH.stat().st_size} backup={bak.name}")


if __name__ == "__main__":
    main()

