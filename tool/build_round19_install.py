# -*- coding: utf-8 -*-
"""根据 pre-round19 备份与当前 BSP 重建第十九批四图安装记录。"""
from __future__ import annotations

import json
import struct
import hashlib
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_plan_round19_20261123.json"
BACKUP = ROOT / "maps" / "_all_details_round19_backup_20261123"
OUT = ROOT / "reports" / "all_maps_detail_round19_install_20261123.json"


def lumps(d: bytes):
    return [struct.unpack_from("<iii4s", d, 12 + i * 16) for i in range(64)]


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


plan = json.loads(PLAN.read_text(encoding="utf-8"))
rows = []
for name, cfg in plan["maps"].items():
    before = (BACKUP / f"{name}.bsp.before-round19.bsp").read_bytes()
    after = Path(cfg["bsp"]).read_bytes()
    lb, la = lumps(before), lumps(after)
    eb, ea = lb[0][1], la[0][1]
    pvs_b = sha1(before[lb[4][0]:lb[4][0] + lb[4][1]])
    pvs_a = sha1(after[la[4][0]:la[4][0] + la[4][1]])
    changed, kept = [], 0
    for idx in range(1, 64):
        ob, lo, _, _ = lb[idx]
        oa, ln, _, _ = la[idx]
        if lo == 0 and ln == 0:
            continue
        if lo == ln and sha1(before[ob:ob + lo]) == sha1(after[oa:oa + ln]):
            kept += 1
        else:
            changed.append(idx)
    rows.append({
        "map": name,
        "vmf": cfg["vmf"],
        "bsp": cfg["bsp"],
        "added": [x["target"] for x in cfg["add"]],
        "bsp_before": len(before),
        "bsp_after": len(after),
        "ent_before": eb,
        "ent_after": ea,
        "bsp_sha1_before": sha1(before),
        "bsp_sha1_after": sha1(after),
        "pvs_sha1_before": pvs_b,
        "pvs_sha1_after": pvs_a,
        "pvs_same": pvs_b == pvs_a,
        "meta": {
            "entity_lump_offset_before": lb[0][0],
            "entity_lump_offset_after": la[0][0],
            "entity_lump_len_after": ea,
            "lump_hashes_preserved": kept,
            "changed_lumps": changed,
        },
    })
    print(f"{name:15s} {len(before):,}->{len(after):,} ENT {eb:,}->{ea:,} "
          f"PVS {pvs_b[:8]}->{pvs_a[:8]} changed={changed}")

OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"[WRITE] {OUT}")
