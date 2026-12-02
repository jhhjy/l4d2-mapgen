# -*- coding: utf-8 -*-
"""第五批补丁：六个 plasticcrate01a 从 prop_dynamic 改为 prop_dynamic_override。

只改 VMF/BSP 的 ENTITIES 类名，追加完整 ENTITIES 文本并只改 lump 0
偏移/长度；PVS、几何、nav、碰撞一律不动。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import (  # noqa: E402
    BSP_BLOCK_RE,
    ENTITY_RE,
    parse_lumps,
    read_text,
    rebuild_bsp,
    sha1,
    write_text,
)
from install_round5 import replace_class  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = ROOT / "maps" / "_all_details_round5_backup_20261122"
OUT = ROOT / "reports" / "all_maps_detail_round5_cratefix_20261122.json"

MAPS = {
    "metro_c1": (ROOT / "maps" / "campaign" / "metro_c1.vmf", ROOT / "maps" / "campaign" / "metro_c1.bsp", "m1_detail_crate"),
    "metro_c2": (ROOT / "maps" / "campaign" / "metro_c2.vmf", ROOT / "maps" / "campaign" / "metro_c2.bsp", "m2_detail_crate"),
    "metro_c3": (ROOT / "maps" / "campaign" / "metro_c3.vmf", ROOT / "maps" / "campaign" / "metro_c3.bsp", "m3_detail_crate"),
    "island_c1": (ROOT / "maps" / "campaign" / "island_c1.vmf", ROOT / "maps" / "campaign" / "island_c1.bsp", "i1_detail_crate"),
    "island_c2": (ROOT / "maps" / "campaign" / "island_c2.vmf", ROOT / "maps" / "campaign" / "island_c2.bsp", "i2_detail_crate"),
    "island_c3": (ROOT / "maps" / "campaign" / "island_c3.vmf", ROOT / "maps" / "campaign" / "island_c3.bsp", "i3_detail_crate"),
}
OLD = "prop_dynamic"
NEW = "prop_dynamic_override"


def main() -> int:
    BACKUP.mkdir(parents=True, exist_ok=True)
    results = []
    for map_name, (vmf_path, bsp_path, target) in MAPS.items():
        old_vmf = read_text(vmf_path)
        old_bsp = bsp_path.read_bytes()
        old_ent_off, old_ent_len, _v, _f = parse_lumps(old_bsp)[1][0]
        old_ent = old_bsp[old_ent_off:old_ent_off + old_ent_len].decode("latin-1").rstrip("\x00")

        new_vmf, ok_vmf = replace_class(old_vmf, target, OLD, NEW, ENTITY_RE)
        if not ok_vmf:
            raise RuntimeError(f"{map_name} VMF 找不到 {target} 的 {OLD}")
        new_ent_text, ok_bsp = replace_class(old_ent, target, OLD, NEW, BSP_BLOCK_RE)
        if not ok_bsp:
            raise RuntimeError(f"{map_name} BSP 找不到 {target} 的 {OLD}")
        new_ent = (new_ent_text.rstrip() + "\x00").encode("latin-1")
        new_bsp, meta = rebuild_bsp(old_bsp, new_ent)

        pvs_before = sha1(old_bsp[parse_lumps(old_bsp)[1][4][0]:parse_lumps(old_bsp)[1][4][0] + parse_lumps(old_bsp)[1][4][1]])
        pvs_after = sha1(new_bsp[parse_lumps(new_bsp)[1][4][0]:parse_lumps(new_bsp)[1][4][0] + parse_lumps(new_bsp)[1][4][1]])
        if pvs_before != pvs_after:
            raise RuntimeError(f"{map_name} PVS 变化: {pvs_before} -> {pvs_after}")

        b_vmf = BACKUP / f"{map_name}.vmf.before-cratefix.vmf"
        b_bsp = BACKUP / f"{map_name}.bsp.before-cratefix.bsp"
        if not b_vmf.exists():
            b_vmf.write_bytes(old_vmf.encode("utf-8"))
        if not b_bsp.exists():
            b_bsp.write_bytes(old_bsp)
        write_text(vmf_path, new_vmf)
        bsp_path.write_bytes(new_bsp)

        row = {
            "map": map_name,
            "target": target,
            "old": OLD,
            "new": NEW,
            "bsp_before": len(old_bsp),
            "bsp_after": len(new_bsp),
            "ent_before": old_ent_len,
            "ent_after": len(new_ent),
            "bsp_sha1_before": sha1(old_bsp),
            "bsp_sha1_after": sha1(new_bsp),
            "pvs_sha1": pvs_before,
            "pvs_same": pvs_before == pvs_after,
            "meta": meta,
        }
        results.append(row)
        print(f"{map_name:12s} {target:18s} {len(old_bsp):,}->{len(new_bsp):,} PVS same={row['pvs_same']}")

    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
