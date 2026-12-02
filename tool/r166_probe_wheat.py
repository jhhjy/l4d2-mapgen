# -*- coding: utf-8 -*-
"""R166：读取 wheat_c2 起点/静态道具/包围盒，并查可用信箱与围栏模型。

只读，不修改 BSP。所有输出用 JSON，便于后续脚本消费。
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
OUT = ROOT / "reports" / "r166_wheat_probe.json"


def main() -> None:
    """输出起点、模型统计、若干道具位置。"""
    bsp = BSP(str(BSP_PATH))
    ents = bsp.ents.entities

    starts = []
    for idx, ent in enumerate(ents):
        cls = ent["classname"]
        if cls.startswith("info_player_start"):
            starts.append({
                "index": idx,
                "classname": cls,
                "origin": ent.get("origin", ""),
                "angles": ent.get("angles", ""),
                "targetname": ent.get("targetname", ""),
            })

    # 统计模型路径，找可用的信箱/围栏类资源。
    model_counts = {}
    dynamic_positions = []
    for idx, ent in enumerate(ents):
        model = ent.get("model", "")
        cls = ent.get("classname", "")
        if model:
            model_counts[model] = model_counts.get(model, 0) + 1
        if cls in ("prop_dynamic", "prop_dynamic_override", "prop_static") and model:
            dynamic_positions.append({
                "index": idx,
                "classname": cls,
                "model": model,
                "origin": ent.get("origin", ""),
                "angles": ent.get("angles", ""),
                "targetname": ent.get("targetname", ""),
            })

    # 读取 BSP 的 world model 包围盒，确认地图范围。
    world = bsp.lumps[BSP_LUMPS.MODELS].data[:48]
    mins = struct.unpack_from("<3f", world, 24)
    maxs = struct.unpack_from("<3f", world, 36)
    result = {
        "bsp": str(BSP_PATH),
        "bytes": BSP_PATH.stat().st_size,
        "entity_count": len(ents),
        "static_props": len(bsp.props),
        "starts": starts,
        "world_bounds": {"mins": mins, "maxs": maxs},
        "unique_models": len(model_counts),
        "mailbox_or_fence_models": sorted(
            m for m in model_counts
            if any(k in m.lower() for k in ("mailbox", "fence", "farm", "road"))
        ),
        "prop_examples": dynamic_positions[:40],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["starts"], ensure_ascii=False))
    print("bounds", mins, maxs)
    print("mailbox/fence models", result["mailbox_or_fence_models"])


if __name__ == "__main__":
    main()
