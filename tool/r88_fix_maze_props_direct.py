# -*- coding: utf-8 -*-
"""R88：用 BSP 实体块直接补回 maze_alone / maze_c3 的 243 个地面杂物。

不跑 -onlyents，不重建 brush 实体；只把 VMF 中 targetname 以 r88_maze_static_
开头的 prop_dynamic 追加到现有 BSP entity lump，保留 HDR/PVS/brush 不动。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "compile_test" / "r88_maze_props_direct"
BACKUP = ROOT / "maps" / "r88_maze_before_direct"

MAPS = [
    ("maze_alone", ROOT / "maps" / "campaign" / "maze_alone.vmf", ROOT / "maps" / "maze_alone.bsp"),
    ("maze_c3", ROOT / "maps" / "campaign" / "maze_c3.vmf", ROOT / "maps" / "maze_c3.bsp"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    BACKUP.mkdir(parents=True, exist_ok=True)
    results = []
    for name, vmf_path, bsp_path in MAPS:
        shutil.copy2(vmf_path, BACKUP / f"{name}.vmf")
        shutil.copy2(bsp_path, BACKUP / f"{name}.bsp")

        vmf = VMF.parse(vmf_path)
        props = [e for e in vmf.entities
                 if e["classname"] == "prop_dynamic"
                 and e.get("targetname", "").startswith(f"r88_maze_static_{name}_")]
        if not props:
            results.append({"map": name, "status": "no_props", "added": 0})
            continue

        bsp = BSP(str(bsp_path))
        before_ents = len(bsp.ents.entities)
        before_hdr = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        before_pvs = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
        existing = {e.get("targetname", "") for e in bsp.ents.entities}
        added = 0
        for ent in props:
            t = ent.get("targetname", "")
            if t in existing:
                continue
            # 用 VMF 实体直接追加，保留 model/origin/angles/skin 等键
            bsp.ents.entities.append(ent)
            existing.add(t)
            added += 1

        after_hdr = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
        after_pvs = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
        if before_hdr != after_hdr or before_pvs != after_pvs:
            results.append({"map": name, "status": "lump_changed",
                            "hdr": [before_hdr, after_hdr], "pvs": [before_pvs, after_pvs]})
            continue
        bsp.save(str(bsp_path))
        shutil.copy2(bsp_path, GAME / "maps" / f"{name}.bsp")
        results.append({
            "map": name, "status": "ok", "added": added,
            "entities": [before_ents, len(bsp.ents.entities)],
            "hdr": after_hdr, "pvs": after_pvs,
            "bytes": bsp_path.stat().st_size,
        })
        print(name, "OK added", added, "ents", before_ents, "->", len(bsp.ents.entities), flush=True)

    (OUT / "result.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
