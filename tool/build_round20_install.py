# -*- coding: utf-8 -*-
"""第二十批安装正式记录：按当前 BSP 与 pre-round20 备份重算，避免沿用旧 m1 记录。

只读 BSP 头与 ENTITIES/PVS lump，不写 BSP；输出 all_maps_detail_round20_install_20261123.json。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_plan_round20_20261123.json"
BACKUP = ROOT / "maps" / "_all_details_round20_backup_20261123"
OUT = ROOT / "reports" / "all_maps_detail_round20_install_20261123.json"
UNCHANGED_LUMPS = 64


def sha1_bytes(data: bytes) -> str:
    """返回大写 SHA1，便于和既有报告口径对齐。"""
    return hashlib.sha1(data).hexdigest().upper()


def lumps(data: bytes):
    """读取 Source BSP 的 64 个 lump 头。"""
    return [struct.unpack_from("<iii4s", data, 12 + i * 16) for i in range(UNCHANGED_LUMPS)]


def main() -> int:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    rows = []
    for map_name, cfg in plan["maps"].items():
        before = (BACKUP / f"{map_name}.bsp.before-round20.bsp").read_bytes()
        after = Path(cfg["bsp"]).read_bytes()
        lb, la = lumps(before), lumps(after)

        ent_before = lb[0][1]
        ent_after = la[0][1]
        pvs_before = sha1_bytes(before[lb[4][0]:lb[4][0] + lb[4][1]])
        pvs_after = sha1_bytes(after[la[4][0]:la[4][0] + la[4][1]])

        added = []
        for item in cfg.get("add", []):
            added.append({
                "target": item["target"],
                "model": item["model"],
                "origin": [item["x"], item["y"], item["z"]],
                "yaw": item["yaw"],
                "classname": item.get("classname", "prop_dynamic_override"),
            })

        rows.append({
            "map": map_name,
            "vmf": cfg["vmf"],
            "bsp": cfg["bsp"],
            "added": [x["target"] for x in added],
            "added_items": added,
            "bsp_before": len(before),
            "bsp_after": len(after),
            "bsp_delta": len(after) - len(before),
            "ent_before": ent_before,
            "ent_after": ent_after,
            "ent_delta": ent_after - ent_before,
            "bsp_sha1_before": sha1_bytes(before),
            "bsp_sha1_after": sha1_bytes(after),
            "pvs_sha1_before": pvs_before,
            "pvs_sha1_after": pvs_after,
            "pvs_same": pvs_before == pvs_after,
            "backup_bsp": str(BACKUP / f"{map_name}.bsp.before-round20.bsp"),
            "backup_vmf": str(BACKUP / f"{map_name}.vmf.before-round20.vmf"),
        })
        print(
            f"{map_name:15s} BSP {len(before):,}->{len(after):,} "
            f"ENT {ent_before:,}->{ent_after:,} PVS {pvs_before[:8]}->{pvs_after[:8]}"
        )

    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
