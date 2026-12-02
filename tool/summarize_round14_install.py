# -*- coding: utf-8 -*-
"""重建第十四批安装总记录：从 round14 备份与当前 BSP 计算真实增量。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import parse_lumps, sha1  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_plan_round14_20261123.json"
BACKUP = ROOT / "maps" / "_all_details_round14_backup_20261123"
OUT = ROOT / "reports" / "all_maps_detail_round14_install_20261123.json"


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    rows = []
    for map_name, cfg in plan["maps"].items():
        before = (BACKUP / f"{map_name}.bsp.before-round14.bsp").read_bytes()
        after = Path(cfg["bsp"]).read_bytes()
        header0, lumps0 = parse_lumps(before)
        header1, lumps1 = parse_lumps(after)
        ent0 = before[lumps0[0][0]:lumps0[0][0] + lumps0[0][1]].decode("latin-1").rstrip("\x00")
        ent1 = after[lumps1[0][0]:lumps1[0][0] + lumps1[0][1]].decode("latin-1").rstrip("\x00")
        added = []
        for item in cfg["add"]:
            target = item["target"]
            if f'"targetname" "{target}"' not in ent0 and f'"targetname" "{target}"' in ent1:
                added.append(target)
        pvs0 = sha1(before[lumps0[4][0]:lumps0[4][0] + lumps0[4][1]])
        pvs1 = sha1(after[lumps1[4][0]:lumps1[4][0] + lumps1[4][1]])
        rows.append({
            "map": map_name,
            "vmf": cfg["vmf"],
            "bsp": cfg["bsp"],
            "added": added,
            "bsp_before": len(before),
            "bsp_after": len(after),
            "bsp_delta": len(after) - len(before),
            "ent_before": lumps0[0][1],
            "ent_after": lumps1[0][1],
            "bsp_sha1_before": sha1(before),
            "bsp_sha1_after": sha1(after),
            "pvs_sha1_before": pvs0,
            "pvs_sha1_after": pvs1,
            "pvs_same": pvs0 == pvs1,
            "entity_lump_offset": lumps1[0][0],
        })
        print(f"{map_name:15s} +{rows[-1]['bsp_delta']:,} BSP {len(before):,}->{len(after):,} "
              f"ENT {lumps0[0][1]:,}->{lumps1[0][1]:,} PVS same={pvs0 == pvs1} added={added}")

    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
