# -*- coding: utf-8 -*-
"""把迷宫两个纸箱从 prop_dynamic 改成 prop_dynamic_override。

原因：cardboard_box04.mdl 是 prop_physics 专用模型，普通 prop_dynamic
会在地图加载时把自己移除；prop_dynamic_override 才允许这类模型当纯视觉道具。
只改 ENTITIES，不动几何、PVS、碰撞。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install_all_details import rebuild_bsp, parse_lumps, sha1  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_alone.vmf"
BSP = ROOT / "maps" / "maze_alone.bsp"
BACKUP = ROOT / "maps" / "_all_details_round2_backup_20261122"
TARGETS = {"maze_detail_box1", "maze_detail_box2"}

VMF_BLOCK_RE = re.compile(r"entity\s*\{[^{}]*\}", re.S)
BSP_BLOCK_RE = re.compile(r"\{[^{}]*\}", re.S)


def patch_block(block: str) -> str:
    """只替换目标实体块里的 classname。"""
    if any(f'"targetname" "{t}"' in block for t in TARGETS):
        return block.replace('"classname" "prop_dynamic"', '"classname" "prop_dynamic_override"', 1)
    return block


def main() -> int:
    with VMF.open("r", encoding="utf-8", newline="") as f:
        vmf = f.read()
    data = BSP.read_bytes()
    header, lumps = parse_lumps(data)
    ent_off, ent_len, _, _ = lumps[0]
    ent = data[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")

    new_vmf, vmf_n = VMF_BLOCK_RE.subn(lambda m: patch_block(m.group(0)), vmf)
    new_ent_text, bsp_n = BSP_BLOCK_RE.subn(lambda m: patch_block(m.group(0)), ent)
    if vmf_n == 0 or bsp_n == 0:
        raise RuntimeError("没有找到可替换的实体块")

    BACKUP.mkdir(parents=True, exist_ok=True)
    bak_vmf = BACKUP / "maze_alone.vmf.before-boxclass.vmf"
    bak_bsp = BACKUP / "maze_alone.bsp.before-boxclass.bsp"
    if not bak_vmf.exists():
        bak_vmf.write_bytes(VMF.read_bytes())
    if not bak_bsp.exists():
        bak_bsp.write_bytes(data)

    new_ent = (new_ent_text.rstrip() + "\x00").encode("latin-1")
    new_bsp, meta = rebuild_bsp(data, new_ent)
    with VMF.open("w", encoding="utf-8", newline="") as f:
        f.write(new_vmf)
    BSP.write_bytes(new_bsp)

    _, new_lumps = parse_lumps(new_bsp)
    pvs_off, pvs_len, _, _ = new_lumps[4]
    old_pvs_off, old_pvs_len, _, _ = lumps[4]
    print("VMF 块命中", vmf_n, "BSP 块命中", bsp_n)
    print("BSP", f"{len(data):,}->{len(new_bsp):,}", "ENT", f"{ent_len:,}->{len(new_ent):,}", meta)
    print("PVS", sha1(data[old_pvs_off:old_pvs_off + old_pvs_len])[:8], "->", sha1(new_bsp[pvs_off:pvs_off + pvs_len])[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
