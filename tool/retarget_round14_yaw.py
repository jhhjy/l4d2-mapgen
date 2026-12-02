# -*- coding: utf-8 -*-
"""微调第十四批已安装实体的 yaw：只改 VMF/BSP 中目标实体的 angles。"""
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
    parse_lumps,
    read_text,
    rebuild_bsp,
    sha1,
    write_text,
)

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")


def set_yaw_in_text(text: str, target: str, yaw: int, pattern: re.Pattern) -> tuple[str, bool]:
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{target}"' not in block:
            return block
        new_block, n = re.subn(r'("angles"\s+"0 )[-\d.]+( 0")', rf'\g<1>{yaw}\g<2>', block, count=1)
        if n:
            changed = True
        return new_block

    return pattern.sub(repl, text), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--yaw", type=int, required=True)
    ap.add_argument("--plan", default=str(ROOT / "reports" / "all_maps_detail_plan_round14_20261123.json"))
    ap.add_argument("--backup", default=str(ROOT / "maps" / "_all_details_round14_retarget_backup_20261123"))
    args = ap.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    cfg = plan["maps"][args.map]
    vmf_path = Path(cfg["vmf"])
    bsp_path = Path(cfg["bsp"])
    old_vmf = read_text(vmf_path)
    old_bsp = bsp_path.read_bytes()

    new_vmf, ok_vmf = set_yaw_in_text(old_vmf, args.target, args.yaw, ENTITY_RE)
    if not ok_vmf:
        raise RuntimeError(f"{args.map} VMF 找不到 {args.target} 的 angles")

    _header, lumps = parse_lumps(old_bsp)
    ent_off, ent_len, _ver, _four = lumps[0]
    ent = old_bsp[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
    new_ent_text, ok_bsp = set_yaw_in_text(ent, args.target, args.yaw, BSP_BLOCK_RE)
    if not ok_bsp:
        raise RuntimeError(f"{args.map} BSP 找不到 {args.target} 的 angles")
    new_ent = (new_ent_text.rstrip() + "\x00").encode("latin-1")
    new_bsp, meta = rebuild_bsp(old_bsp, new_ent)

    pvs_before = sha1(old_bsp[lumps[4][0]:lumps[4][0] + lumps[4][1]])
    _h2, new_lumps = parse_lumps(new_bsp)
    pvs_after = sha1(new_bsp[new_lumps[4][0]:new_lumps[4][0] + new_lumps[4][1]])
    if pvs_before != pvs_after:
        raise RuntimeError("PVS 变了")

    backup = Path(args.backup)
    backup.mkdir(parents=True, exist_ok=True)
    for src, suffix in ((vmf_path, "vmf"), (bsp_path, "bsp")):
        bak = backup / f"{args.map}.{args.target}.before-yaw{args.yaw}.{suffix}"
        if not bak.exists():
            bak.write_bytes(src.read_bytes())

    write_text(vmf_path, new_vmf)
    bsp_path.write_bytes(new_bsp)

    for item in cfg["add"]:
        if item["target"] == args.target:
            item["yaw"] = args.yaw
    Path(args.plan).write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{args.map} {args.target} yaw->{args.yaw} BSP {len(old_bsp):,}->{len(new_bsp):,} PVS same={pvs_before == pvs_after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
