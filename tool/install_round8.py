# -*- coding: utf-8 -*-
"""第八批：9 图各补 1 件生活/施工痕迹。

只改 VMF 与 BSP 的 ENTITIES lump；几何、PVS、nav、碰撞、光照全部不动。
c1 的报刊架替换由 replace_round8_c1_newsstand.py 单独处理。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import (  # noqa: E402
    append_entities,
    max_id,
    parse_lumps,
    read_text,
    rebuild_bsp,
    sha1,
    write_text,
)
from install_round5 import make_entity  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEFAULT_PLAN = ROOT / "reports" / "all_maps_detail_plan_round8_20261122.json"
DEFAULT_BACKUP = ROOT / "maps" / "_all_details_round8_backup_20261122"
DEFAULT_OUT = ROOT / "reports" / "all_maps_detail_round8_install_20261122.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", nargs="*", default=None, help="只处理这些图")
    ap.add_argument("--plan", default=str(DEFAULT_PLAN))
    ap.add_argument("--backup", default=str(DEFAULT_BACKUP))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    backup = Path(args.backup)
    backup.mkdir(parents=True, exist_ok=True)
    results = []

    for map_name, cfg in plan["maps"].items():
        if args.maps and map_name not in args.maps:
            continue
        vmf_path = Path(cfg["vmf"])
        bsp_path = Path(cfg["bsp"])
        old_vmf = read_text(vmf_path)
        old_bsp = bsp_path.read_bytes()

        # 1) 解析 BSP ENTITIES 与全部 lump
        _header, lumps = parse_lumps(old_bsp)
        ent_off, ent_len, _ver, _four = lumps[0]
        ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")

        # 2) 追加新实体（VMF 外层需要 entity 关键字，BSP 不需要）
        next_id = max(max_id(old_vmf), max_id(ent)) + 1
        new_blocks = []
        new_vmf_blocks = []
        added_targets = []
        for item in cfg.get("add", []):
            target = item["target"]
            if f'"targetname" "{target}"' in old_vmf or f'"targetname" "{target}"' in ent:
                print(f"[SKIP] {map_name} 已存在 {target}")
                continue
            block = make_entity(next_id, item)
            next_id += 1
            new_blocks.append(block)
            new_vmf_blocks.append("entity\n" + block)
            added_targets.append(target)

        new_vmf = append_entities(old_vmf, new_vmf_blocks) if new_vmf_blocks else old_vmf
        new_ent = (ent.rstrip() + "\n" + "".join(new_blocks) + "\x00").encode("latin-1")
        new_bsp, meta = rebuild_bsp(old_bsp, new_ent)

        # 3) 校验 PVS 与其余 lump
        pvs_before = sha1(old_bsp[lumps[4][0]:lumps[4][0] + lumps[4][1]])
        _, new_lumps = parse_lumps(new_bsp)
        pvs_after = sha1(new_bsp[new_lumps[4][0]:new_lumps[4][0] + new_lumps[4][1]])
        if pvs_before != pvs_after:
            raise RuntimeError(f"{map_name} PVS 哈希变化: {pvs_before} -> {pvs_after}")

        result = {
            "map": map_name,
            "vmf": str(vmf_path),
            "bsp": str(bsp_path),
            "added": added_targets,
            "bsp_before": len(old_bsp),
            "bsp_after": len(new_bsp),
            "ent_before": ent_len,
            "ent_after": len(new_ent),
            "bsp_sha1_before": sha1(old_bsp),
            "bsp_sha1_after": sha1(new_bsp),
            "pvs_sha1_before": pvs_before,
            "pvs_sha1_after": pvs_after,
            "pvs_same": pvs_before == pvs_after,
            "meta": meta,
        }
        print(
            f"{map_name:15s} add={len(result['added'])} "
            f"BSP {len(old_bsp):,}->{len(new_bsp):,} ENT {ent_len:,}->{len(new_ent):,} "
            f"PVS {pvs_before[:8]}->{pvs_after[:8]}"
        )

        if not args.dry_run and (new_vmf != old_vmf or new_bsp != old_bsp):
            b_vmf = backup / f"{map_name}.vmf.before-round8.vmf"
            b_bsp = backup / f"{map_name}.bsp.before-round8.bsp"
            if not b_vmf.exists():
                b_vmf.write_bytes(old_vmf.encode("utf-8"))
            if not b_bsp.exists():
                b_bsp.write_bytes(old_bsp)
            write_text(vmf_path, new_vmf)
            bsp_path.write_bytes(new_bsp)

        results.append(result)

    out_path = Path(args.out)
    if not args.dry_run:
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[WRITE] {out_path}")
    else:
        print("[DRY-RUN] 未写入")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
