# -*- coding: utf-8 -*-
"""R235：只改 island_c1 的 water_lod_control，让远海不再提前切成廉价平面。

为什么不用 vbsp 重编：本轮只要把 ENT 里的 1000/2000 改成 6000/9000，
字节长度不变，原地替换即可保住 PVS/HDR/所有 lump 偏移；重编会重做光照与 VIS。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c1.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r235_island_c1_waterlod.json"

OLD_START = b'"cheapwaterstartdistance" "1000"'
NEW_START = b'"cheapwaterstartdistance" "6000"'
OLD_END = b'"cheapwaterenddistance" "2000"'
NEW_END = b'"cheapwaterenddistance" "9000"'


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """原地替换 ENT 键值，并同步 VMF 与游戏 loose。"""
    raw = BSP.read_bytes()
    before = len(raw)
    off, length = struct.unpack_from("<ii", raw, 12)
    ent = raw[off:off + length]
    if b"water_lod_control" not in ent:
        raise SystemExit("ENT 里没有 water_lod_control")
    if ent.count(OLD_START) != 1 or ent.count(OLD_END) != 1:
        raise SystemExit(
            f"键值出现次数异常 start={ent.count(OLD_START)} end={ent.count(OLD_END)}"
        )
    ent2 = ent.replace(OLD_START, NEW_START).replace(OLD_END, NEW_END)
    if len(ent2) != len(ent):
        raise SystemExit("ENT 长度变化，拒绝写回")
    raw2 = raw[:off] + ent2 + raw[off + length:]
    if len(raw2) != before:
        raise SystemExit("BSP 总长度变化，拒绝写回")
    BSP.write_bytes(raw2)

    vmf = VMF.read_text(encoding="utf-8")
    if vmf.count('"cheapwaterstartdistance" "1000"') != 1:
        raise SystemExit("VMF start 键值次数异常")
    if vmf.count('"cheapwaterenddistance" "2000"') != 1:
        raise SystemExit("VMF end 键值次数异常")
    vmf2 = vmf.replace(
        '"cheapwaterstartdistance" "1000"',
        '"cheapwaterstartdistance" "6000"',
    ).replace(
        '"cheapwaterenddistance" "2000"',
        '"cheapwaterenddistance" "9000"',
    )
    VMF.write_text(vmf2, encoding="utf-8")

    shutil.copy2(BSP, GAME_BSP)
    result = {
        "round": "R235",
        "map": "island_c1",
        "entity": "water_lod_control",
        "change": {"cheapwaterstartdistance": [1000, 6000], "cheapwaterenddistance": [2000, 9000]},
        "bsp": {
            "bytes_before": before,
            "bytes_after": len(raw2),
            "sha_before": hashlib.sha256(raw).hexdigest().upper(),
            "sha_after": sha(BSP),
            "ent_offset": off,
            "ent_length": length,
            "only_ent_changed": len(raw2) == before,
        },
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "game_bsp_sha256": sha(GAME_BSP),
        "game_bsp_match": sha(GAME_BSP) == sha(BSP),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
