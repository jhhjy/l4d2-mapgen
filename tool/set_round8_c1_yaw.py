# -*- coding: utf-8 -*-
"""把 c1 报刊架的朝向从 12 度转到 90 度，让长边侧对机位。"""
from __future__ import annotations

import argparse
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
VMF = ROOT / "maps/campaign/skyscraper_c1.vmf"
BSP = ROOT / "maps/campaign/skyscraper_c1.bsp"
TARGET = "c1_detail_newsstand"
NEW_ANGLES = "0 90 0"


def set_angles(text: str, pattern: re.Pattern) -> tuple[str, bool]:
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        if f'"targetname" "{TARGET}"' not in block:
            return block
        block2, n = re.subn(r'("angles"\s+")[^"]*(")', lambda m: m.group(1) + NEW_ANGLES + m.group(2), block, count=1)
        if n:
            changed = True
        return block2

    return pattern.sub(repl, text), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    vmf_text = read_text(VMF)
    bsp_bytes = BSP.read_bytes()
    _header, lumps = parse_lumps(bsp_bytes)
    ent_off, ent_len, _ver, _four = lumps[0]
    ent_text = bsp_bytes[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")

    new_vmf, vmf_changed = set_angles(vmf_text, ENTITY_RE)
    new_ent, ent_changed = set_angles(ent_text, BSP_BLOCK_RE)
    if not vmf_changed or not ent_changed:
        raise SystemExit(f"改朝向失败 VMF={vmf_changed} ENT={ent_changed}")
    new_bsp, meta = rebuild_bsp(bsp_bytes, (new_ent.rstrip() + "\x00").encode("latin-1"))

    pvs_before = sha1(bsp_bytes[lumps[4][0]:lumps[4][0] + lumps[4][1]])
    _, nl = parse_lumps(new_bsp)
    pvs_after = sha1(new_bsp[nl[4][0]:nl[4][0] + nl[4][1]])
    if pvs_before != pvs_after:
        raise SystemExit("PVS 变了")
    print(f"[OK] angles -> {NEW_ANGLES} BSP {len(bsp_bytes):,}->{len(new_bsp):,} PVS {pvs_before[:8]} 不变")
    if args.write:
        write_text(VMF, new_vmf)
        BSP.write_bytes(new_bsp)
        print("[WRITE] c1 VMF/BSP")
    else:
        print("[DRY-RUN] 未写入")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
