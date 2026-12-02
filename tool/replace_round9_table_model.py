# -*- coding: utf-8 -*-
"""把第九批 c1/c3 的伞柱模型换成真正会渲染的折叠桌。

从 pre-round9 备份重建，避免在已改坏的 BSP 上再叠死数据。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import max_id, parse_lumps, read_text, rebuild_bsp, sha1  # noqa: E402
from install_round5 import make_entity  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
PLAN = ROOT / "reports" / "all_maps_detail_plan_round9_20261122.json"
BACKUP = ROOT / "maps" / "_all_details_round9_backup_20261122"
OUT = ROOT / "reports" / "all_maps_detail_round9_tablefix_20261122.json"
MODEL = "models/props_interiors/table_folding.mdl"
FIX = {
    "skyscraper_c1": {"target": "c1_detail_cafe_table", "old_z": "597.432", "new_z": 597.589},
    "skyscraper_c3": {"target": "c3_detail_cafe_table", "old_z": "382.4317", "new_z": 382.589},
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None)
    args = ap.parse_args()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    results = []
    for map_name, fix in FIX.items():
        if args.maps and map_name not in args.maps:
            continue
        cfg = plan["maps"][map_name]
        vmf_path = Path(cfg["vmf"])
        bsp_path = Path(cfg["bsp"])
        pre_bsp_path = BACKUP / f"{map_name}.bsp.before-round9.bsp"
        if not pre_bsp_path.exists():
            raise RuntimeError(f"缺 pre-round9 BSP: {pre_bsp_path}")

        old_vmf = read_text(vmf_path)
        old_origin = f'"origin" "{cfg["add"][0]["x"]:g} {cfg["add"][0]["y"]:g} {fix["old_z"]}"'
        if old_vmf.count(fix["target"]) != 1 or old_vmf.count("round_table_umbrella001") != 1:
            raise RuntimeError(f"{map_name} 目标实体不唯一")
        if old_vmf.count(old_origin) != 1:
            raise RuntimeError(f"{map_name} 旧 origin 不唯一: {old_origin}")
        new_origin = f'"origin" "{cfg["add"][0]["x"]:g} {cfg["add"][0]["y"]:g} {fix["new_z"]}"'
        new_vmf = old_vmf.replace("models/props_urban/round_table_umbrella001.mdl", MODEL).replace(old_origin, new_origin)
        if new_vmf.count(MODEL) != 1:
            raise RuntimeError(f"{map_name} VMF 新模型数量异常")

        old_bsp = pre_bsp_path.read_bytes()
        _header, lumps = parse_lumps(old_bsp)
        ent_off, ent_len, _ver, _four = lumps[0]
        ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
        if f'"targetname" "{fix["target"]}"' in ent:
            raise RuntimeError(f"{map_name} pre BSP 已含目标实体")
        item = dict(cfg["add"][0])
        item.update({"model": MODEL, "z": fix["new_z"]})
        block = make_entity(max(max_id(new_vmf), max_id(ent)) + 1, item)
        new_ent = (ent.rstrip() + "\n" + block + "\x00").encode("latin-1")
        new_bsp, _meta = rebuild_bsp(old_bsp, new_ent)

        pvs_before = sha1(old_bsp[lumps[4][0]:lumps[4][0] + lumps[4][1]])
        _, new_lumps = parse_lumps(new_bsp)
        pvs_after = sha1(new_bsp[new_lumps[4][0]:new_lumps[4][0] + new_lumps[4][1]])
        if pvs_before != pvs_after:
            raise RuntimeError(f"{map_name} PVS 哈希变化")

        bad_copy = BACKUP / f"{map_name}.bsp.round9_bad_umbrella.bsp"
        if not bad_copy.exists() and bsp_path.exists():
            bad_copy.write_bytes(bsp_path.read_bytes())

        vmf_path.write_text(new_vmf, encoding="utf-8")
        bsp_path.write_bytes(new_bsp)
        results.append({
            "map": map_name,
            "target": fix["target"],
            "model": MODEL,
            "z": fix["new_z"],
            "bsp_before": len(old_bsp),
            "bsp_after": len(new_bsp),
            "pvs_same": pvs_before == pvs_after,
        })
        print(f"{map_name} {len(old_bsp):,}->{len(new_bsp):,} PVS same={pvs_before==pvs_after}")

    if not args.maps:
        OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[WRITE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
