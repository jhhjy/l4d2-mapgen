# -*- coding: utf-8 -*-
"""R245：metro_c1 修复后 VMF 与改前 BSP 实体对账。

只读比较，不写地图。目的：判断 VMF 的 641 个实体是否只是
prop_static + worldspawn 的正常包含，还是重编译会多出/丢失点实体。
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from srctools import vmf
from srctools.bsp import BSP as BSPFile

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
BACKUP = Path(r"D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651")
OLD_BSP = BACKUP / "metro_c1_pre.bsp"
OUT = ROOT / "reports" / "r245_metro_c1_entity_compare.json"


def key(ent_or_dict) -> str:
    """用 classname/targetname/model 组成可对账身份串。"""
    def get(name: str) -> str:
        try:
            return str(ent_or_dict[name])
        except Exception:
            return ""

    return "|".join([get("classname"), get("targetname"), get("model")])


def main() -> int:
    doc = vmf.VMF.parse(VMF)
    old = BSPFile(OLD_BSP)

    vmf_all = Counter(key(ent) for ent in doc.entities)
    # 排除 worldspawn 与 prop_static，得到 VMF 点实体，便于与 BSP ents 对比。
    vmf_points = Counter(
        key(ent) for ent in doc.entities
        if str(ent["classname"]) not in {"worldspawn", "prop_static"}
    )
    bsp_points = Counter(key(ent) for ent in old.ents.entities)

    vmf_classes = Counter(str(ent["classname"]) for ent in doc.entities)
    bsp_classes = Counter(str(ent["classname"]) for ent in old.ents.entities)

    result = {
        "round": "R245",
        "map": "metro_c1",
        "vmf_entities_all": len(doc.entities),
        "vmf_static_entities": vmf_classes.get("prop_static", 0),
        "vmf_worldspawn": vmf_classes.get("worldspawn", 0),
        "vmf_point_entities_excluding_static": sum(vmf_points.values()),
        "bsp_point_entities": len(old.ents.entities),
        "bsp_static_props": len(list(old.props)),
        "vmf_classes_selected": {
            k: vmf_classes.get(k, 0) for k in
            ("worldspawn", "prop_static", "prop_dynamic", "prop_dynamic_override", "func_detail", "func_brush", "light", "info_player_start")
        },
        "bsp_classes_selected": {
            k: bsp_classes.get(k, 0) for k in
            ("worldspawn", "prop_static", "prop_dynamic", "prop_dynamic_override", "func_detail", "func_brush", "light", "info_player_start")
        },
        "vmf_only_points": sorted((vmf_points - bsp_points).elements()),
        "bsp_only_points": sorted((bsp_points - vmf_points).elements()),
        "vmf_only_point_count": sum((vmf_points - bsp_points).values()),
        "bsp_only_point_count": sum((bsp_points - vmf_points).values()),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
