# -*- coding: utf-8 -*-
"""第五批：六图各补 1 个纯视觉小件，并修迷宫/农场木托盘类名。

只改 VMF 与 BSP 的 ENTITIES lump；BSP 用“追加完整 ENTITIES、只改 lump 0
偏移/长度”的方式，几何、PVS、nav、碰撞、光照全部不动。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from install_all_details import (  # noqa: E402
    BSP_BLOCK_RE,
    ENTITY_RE,
    append_entities,
    max_id,
    parse_lumps,
    read_text,
    rebuild_bsp,
    sha1,
    write_text,
)

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DEFAULT_PLAN = ROOT / "reports" / "all_maps_detail_plan_round5_20261122.json"
DEFAULT_BACKUP = ROOT / "maps" / "_all_details_round5_backup_20261122"
DEFAULT_OUT = ROOT / "reports" / "all_maps_detail_round5_install_20261122.json"


def replace_class(text: str, target: str, old: str, new: str, pattern: re.Pattern) -> tuple[str, bool]:
    """按 targetname 精确替换实体块内的 classname。"""
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{target}"' not in block:
            return block
        if f'"classname" "{old}"' not in block:
            return block
        block2, n = re.subn(
            rf'("classname"\s+"){re.escape(old)}(")',
            lambda m: m.group(1) + new + m.group(2),
            block,
            count=1,
        )
        if n:
            changed = True
        return block2

    return pattern.sub(repl, text), changed


def make_entity(entity_id: int, item: dict) -> str:
    """生成 BSP 风格的实体块；VMF 写入时外层再补 entity。"""
    return (
        "{\n"
        f'\t"id" "{entity_id}"\n'
        f'\t"classname" "{item["classname"]}"\n'
        f'\t"angles" "0 {item["yaw"]:g} 0"\n'
        '\t"fademaxdist" "2000"\n'
        '\t"modelscale" "1.0"\n'
        f'\t"origin" "{item["x"]:g} {item["y"]:g} {item["z"]:g}"\n'
        '\t"renderamt" "255"\n'
        '\t"rendercolor" "255 255 255"\n'
        '\t"skin" "0"\n'
        '\t"solid" "0"\n'
        '\t"spawnflags" "0"\n'
        f'\t"targetname" "{item["target"]}"\n'
        f'\t"model" "{item["model"]}"\n'
        "}\n"
    )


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
        vmf = old_vmf

        # 1) 类名修正（只改目标实体块）
        class_fixed = []
        for fix in cfg.get("class_fixes", []):
            vmf, ok_vmf = replace_class(vmf, fix["target"], fix["old"], fix["new"], ENTITY_RE)
            if not ok_vmf:
                raise RuntimeError(f"{map_name} VMF 找不到可修正的 {fix['target']}")
            class_fixed.append({"target": fix["target"], "scope": "vmf", "old": fix["old"], "new": fix["new"]})

        header, lumps = parse_lumps(old_bsp)
        ent_off, ent_len, _ver, _four = lumps[0]
        ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
        new_ent_text = ent
        for fix in cfg.get("class_fixes", []):
            new_ent_text, ok_bsp = replace_class(new_ent_text, fix["target"], fix["old"], fix["new"], BSP_BLOCK_RE)
            if not ok_bsp:
                raise RuntimeError(f"{map_name} BSP 找不到可修正的 {fix['target']}")
            class_fixed.append({"target": fix["target"], "scope": "bsp", "old": fix["old"], "new": fix["new"]})

        # 2) 追加新实体
        next_id = max(max_id(vmf), max_id(new_ent_text)) + 1
        new_blocks = []
        new_vmf_blocks = []
        added_targets = []
        for item in cfg.get("add", []):
            target = item["target"]
            if f'"targetname" "{target}"' in vmf or f'"targetname" "{target}"' in new_ent_text:
                print(f"[SKIP] {map_name} 已存在 {target}")
                continue
            block = make_entity(next_id, item)
            next_id += 1
            new_blocks.append(block)
            new_vmf_blocks.append("entity\n" + block)
            added_targets.append(target)

        new_vmf = append_entities(vmf, new_vmf_blocks) if new_vmf_blocks else vmf
        new_ent = (new_ent_text.rstrip() + "\n" + "".join(new_blocks) + "\x00").encode("latin-1")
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
            "class_fixed": class_fixed,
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
            f"{map_name:15s} add={len(result['added'])} fix={len(class_fixed)} "
            f"BSP {len(old_bsp):,}->{len(new_bsp):,} ENT {ent_len:,}->{len(new_ent):,} "
            f"PVS {pvs_before[:8]}->{pvs_after[:8]}"
        )

        if not args.dry_run and (new_vmf != old_vmf or new_bsp != old_bsp):
            b_vmf = backup / f"{map_name}.vmf.before-round5.vmf"
            b_bsp = backup / f"{map_name}.bsp.before-round5.bsp"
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
