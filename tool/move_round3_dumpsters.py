# -*- coding: utf-8 -*-
"""第三轮：把 c2/c3 广场正中两个 dumpster 挪到北侧楼边。

只改 ENTITIES 里的 origin 文本；新旧字符串等长，直接在活动 ENTITIES
块里原地替换，不追加、不改 BSP 体积、不动 PVS/几何/碰撞/nav。
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from install_all_details import parse_lumps, sha1  # noqa: E402

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = ROOT / "maps" / "_all_details_round3_backup_20261122"

CASES = [
    {
        "map": "skyscraper_c2",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c2.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c2.bsp",
        "target": "c2_detail_dumpster",
        "old": "1750 1650 376.75",
        "new": "1750 2050 376.75",
    },
    {
        "map": "skyscraper_c3",
        "vmf": ROOT / "maps" / "campaign" / "skyscraper_c3.vmf",
        "bsp": ROOT / "maps" / "campaign" / "skyscraper_c3.bsp",
        "target": "c3_detail_dumpster",
        "old": "1650 1650 380.75",
        "new": "1650 2050 380.75",
    },
]


def patch_vmf(text: str, target: str, old: str, new: str) -> str:
    """按 entity 块替换 target 的 origin，要求只命中一次。"""
    blocks = re.split(r"(entity\s*\{[^{}]*\})", text, flags=re.S)
    hit = 0
    for idx, block in enumerate(blocks):
        if f'"targetname" "{target}"' not in block:
            continue
        blocks[idx] = block.replace(f'"origin" "{old}"', f'"origin" "{new}"', 1)
        hit += 1
    if hit != 1:
        raise RuntimeError(f"VMF 命中 {hit} 次：{target}")
    return "".join(blocks)


def main() -> int:
    BACKUP.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        vmf_path, bsp_path = case["vmf"], case["bsp"]
        target = case["target"]
        old, new = case["old"], case["new"]
        if len(old) != len(new):
            raise RuntimeError("新旧 origin 字符串不等长，不能原地替换")

        with vmf_path.open("r", encoding="utf-8", newline="") as f:
            vmf = f.read()
        new_vmf = patch_vmf(vmf, case["target"], old, new)

        data = bsp_path.read_bytes()
        _, lumps = parse_lumps(data)
        ent_off, ent_len, _, _ = lumps[0]
        ent = data[ent_off:ent_off + ent_len].decode("latin-1")
        if f'"targetname" "{target}"' not in ent:
            raise RuntimeError(f"BSP 找不到 {target}")
        old_bytes = f'"origin" "{old}"'.encode("latin-1")
        new_bytes = f'"origin" "{new}"'.encode("latin-1")
        if ent.count(old_bytes.decode("latin-1")) != 1:
            raise RuntimeError(f"BSP origin 命中不是 1 次：{case['target']}")
        new_ent = ent.encode("latin-1")
        start = new_ent.find(old_bytes)
        new_ent = new_ent[:start] + new_bytes + new_ent[start + len(old_bytes):]
        if len(new_ent) != ent_len:
            raise RuntimeError("替换后 ENTITIES 长度变化")

        bak_vmf = BACKUP / f"{vmf_path.name}.before-round3.vmf"
        bak_bsp = BACKUP / f"{bsp_path.name}.before-round3.bsp"
        if not bak_vmf.exists():
            bak_vmf.write_bytes(vmf_path.read_bytes())
        if not bak_bsp.exists():
            bak_bsp.write_bytes(data)

        with vmf_path.open("w", encoding="utf-8", newline="") as f:
            f.write(new_vmf)
        out = bytearray(data)
        out[ent_off:ent_off + ent_len] = new_ent
        bsp_path.write_bytes(bytes(out))

        _, new_lumps = parse_lumps(bytes(out))
        pvs_old = sha1(data[lumps[4][0]:lumps[4][0] + lumps[4][1]])
        pvs_new = sha1(bytes(out)[new_lumps[4][0]:new_lumps[4][0] + new_lumps[4][1]])
        print(f"{case['map']:15s} {case['target']:22s} {old} -> {new} BSP {len(data):,}->{len(bytes(out)):,} PVS {pvs_old[:8]}->{pvs_new[:8]}")
        print("  BSP SHA1", sha1(bytes(out)))
    print(f"[BACKUP] {BACKUP}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
