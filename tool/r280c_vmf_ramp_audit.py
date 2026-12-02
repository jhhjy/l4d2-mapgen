# -*- coding: utf-8 -*-
"""R280C：只读审计 maze_alone 登台梯段的 VMF 世界几何。

目的：R280B 测得登台梯段只有 26–30 单位宽、坡度 33–37°，比 BOT 碰撞盒
（32 单位）还窄。本轮只读列出该 bbox 内的 world solid，拿到 brush 数量、
包围盒与材质，判断"加宽/放缓"是否有几何余量。不写 VMF。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"  # R276 after_bytes=1878825 即此文件，是 BSP 真源
OUT = ROOT / "reports" / "r280c_ramp_solids.json"

# 关注区：登台梯段及其两侧（R280B 实测可走带 x 2125–2151 / y 1628–1802 / z 70–192）。
BOX = (2085.0, 2180.0, 1600.0, 1818.0, 60.0, 250.0)  # (x0,x1,y0,y1,z0,z1)


def main() -> int:
    """遍历世界实体实心体，筛出与关注区相交的 brush。"""
    (x0, x1, y0, y1, z0, z1) = BOX
    vmf = VMF.parse(str(VMF_PATH))

    rows = []
    for solid in vmf.brushes:  # 世界刷实体列表
        try:
            mn, mx = solid.get_bbox()  # srctools 返回 (min, max) 元组
        except Exception:
            continue
        if mx.x < x0 or mn.x > x1 or mx.y < y0 or mn.y > y1 or mx.z < z0 or mn.z > z1:
            continue
        mats = {}
        try:
            for side in solid.sides:  # srctools 的 Solid 用 .sides，不是 .faces
                mats[side.material] = mats.get(side.material, 0) + 1
        except Exception:
            mats = {"<sides-unavailable>": 0}
        rows.append({
            "id": solid.id,
            "min": [round(mn.x, 1), round(mn.y, 1), round(mn.z, 1)],
            "max": [round(mx.x, 1), round(mx.y, 1), round(mx.z, 1)],
            "size": [round(mx.x - mn.x, 1), round(mx.y - mn.y, 1), round(mx.z - mn.z, 1)],
            "faces": len(getattr(solid, "sides", []) or []),
            "materials": mats,
        })

    rows.sort(key=lambda r: (r["min"][2], r["min"][1], r["min"][0]))
    payload = {
        "round": "R280C",
        "vmf": str(VMF_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "box": BOX,
        "world_solids_total": len(vmf.brushes),
        "matched": len(rows),
        "solids": rows,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"matched={len(rows)} total_world_solids={len(vmf.brushes)}")
    for r in rows:
        mat = ",".join(sorted(r["materials"])) if r["materials"] else ""
        print(f"id={r['id']:>5} bbox={r['min']} -> {r['max']} size={r['size']} mat={mat}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
