# -*- coding: utf-8 -*-
"""R270：只读审计 maze_c2 中央庭院 U 台北侧/坡道附近的实体 brush。

不修改 VMF；只列出与目标包围盒相交的 world brush / brush entity，
用于解释 BOT 为何停在 y1240..1440、没有进入坡道 area 865/406。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_c2.vmf"
OUT = ROOT / "reports" / "R270_c2_center_geom_audit.json"
TARGET = (1700, 1350, 0, 2150, 1700, 40)  # xmin,ymin,zmin,xmax,ymax,zmax


def bbox_tuple(solid):
    """返回包围盒；没有平面时返回 None。"""
    try:
        lo, hi = solid.get_bbox()
        return (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z)
    except Exception:
        return None


def intersects(b):
    """判断 bbox 与目标盒是否相交（含边界）。"""
    if b is None:
        return False
    return not (b[3] < TARGET[0] or b[0] > TARGET[3]
                or b[4] < TARGET[1] or b[1] > TARGET[4]
                or b[5] < TARGET[2] or b[2] > TARGET[5])


def mats(solid):
    """收集材质名，便于识别 trigger/工具纹理。"""
    return sorted({side.mat.casefold() for side in solid.sides})


def main() -> int:
    """解析 VMF 并输出与目标区相交的 brush。"""
    vmf = VMF.parse(str(VMF_PATH))
    rows = []
    for solid in vmf.brushes:
        b = bbox_tuple(solid)
        if intersects(b):
            rows.append({
                "owner": "world",
                "classname": "worldspawn",
                "targetname": "",
                "id": solid.id,
                "bbox": [round(v, 2) for v in b],
                "dims": [round(b[3] - b[0], 2), round(b[4] - b[1], 2), round(b[5] - b[2], 2)],
                "materials": mats(solid)[:8],
            })
    for ent in vmf.entities:
        if not ent.is_brush:
            continue
        for solid in ent.solids:
            b = bbox_tuple(solid)
            if intersects(b):
                rows.append({
                    "owner": "entity",
                    "classname": ent["classname"],
                    "targetname": ent.get("targetname", ""),
                    "id": solid.id,
                    "bbox": [round(v, 2) for v in b],
                    "dims": [round(b[3] - b[0], 2), round(b[4] - b[1], 2), round(b[5] - b[2], 2)],
                    "materials": mats(solid)[:8],
                })
    rows.sort(key=lambda r: (r["bbox"][1], r["bbox"][0], r["bbox"][2]))
    OUT.write_text(json.dumps({"target": TARGET, "count": len(rows), "solids": rows},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"target": TARGET, "count": len(rows), "solids": rows},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
