# -*- coding: utf-8 -*-
"""R246：island_c2 湿沙材质切换（复用 R133 c3 已验证方案）。

- BSP：只改 TEXDATA_STRING_DATA 的材质字符串，`island_sand` -> `island_damp`；
  两个名字等长，不移动任何 lump；
- VMF：同步替换所有 `coord2map/island_sand`，保证下次重编译一致；
- 不编译、不改几何/实体/NAV/HDR/PVS；
- `island_damp.vmt` 已在 island_campaign.vpk 内，抽取一份到工程源目录并装到游戏 loose。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r246_island_c2_wetsand_20261201-100421")
VMF = MAPS / "campaign" / "island_c2.vmf"
BSP = MAPS / "campaign" / "island_c2.bsp"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
PACK = MAPS / "island_campaign.vpk"
VMT_NAME = "materials/coord2map/island_damp.vmt"
SRC_VMT = ROOT / "materials" / "coord2map" / "island_damp.vmt"
GAME_VMT = GAME / "materials" / "coord2map" / "island_damp.vmt"
OUT = ROOT / "reports" / "r246_island_c2_wetsand_patch.json"

OLD_NAME = b"coord2map/island_sand\x00"
NEW_NAME = b"coord2map/island_damp\x00"
OLD_TEXT = b"coord2map/island_sand"
NEW_TEXT = b"coord2map/island_damp"
LH = 12
LUMPS = 64


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """替换 BSP 字符串表与 VMF 材质引用。"""
    if not BACKUP.exists():
        raise RuntimeError("R246 备份缺失")
    raw = BSP.read_bytes()
    if len(raw) != 26_969_380:
        raise RuntimeError(f"BSP 大小异常：{len(raw)}")
    if sha(raw) != "33F057626CA6C8CB5EA9A5D4A8815CEA9A702FC87A0C60AAC559DC94B9FEBEBC":
        raise RuntimeError("BSP 哈希不是 R236 终版")
    if NEW_NAME in raw:
        raise RuntimeError("BSP 已含 island_damp，拒绝重复替换")

    hdr = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(LUMPS)]
    idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    off, length = hdr[idx][0], hdr[idx][1]
    blob = raw[off:off + length]
    count = blob.count(OLD_NAME)
    if count <= 0:
        raise RuntimeError(f"BSP 字符串表没有 island_sand：{count}")
    patched = blob.replace(OLD_NAME, NEW_NAME)
    if len(patched) != len(blob):
        raise RuntimeError("BSP 字符串表长度变化")
    final = raw[:off] + patched + raw[off + length:]
    if len(final) != len(raw):
        raise RuntimeError("BSP 总长度变化")

    changed = []
    h2 = [struct.unpack_from("<iiii", final, LH + i * 16) for i in range(LUMPS)]
    for i in range(LUMPS):
        a, b = hdr[i], h2[i]
        if raw[a[0]:a[0] + a[1]] != final[b[0]:b[0] + b[1]] or a != b:
            changed.append(i)
    if changed != [idx]:
        raise RuntimeError(f"BSP 改动 lump 异常：{changed}")

    vmf = VMF.read_bytes()
    if NEW_TEXT in vmf:
        raise RuntimeError("VMF 已含 island_damp，拒绝重复替换")
    vmf_count = vmf.count(OLD_TEXT)
    if vmf_count <= 0:
        raise RuntimeError(f"VMF 没有 island_sand 引用：{vmf_count}")
    vmf2 = vmf.replace(OLD_TEXT, NEW_TEXT)
    if len(vmf2) != len(vmf):
        raise RuntimeError("VMF 长度变化")

    BSP.write_bytes(final)
    VMF.write_bytes(vmf2)
    shutil.copy2(BSP, GAME_BSP)

    # island_damp.vmt 已在包内；抽取到工程源目录与游戏 loose，便于源码交付与本地测试。
    pack = VPK(str(PACK))
    vmt_bytes = pack[VMT_NAME].read()
    SRC_VMT.parent.mkdir(parents=True, exist_ok=True)
    GAME_VMT.parent.mkdir(parents=True, exist_ok=True)
    SRC_VMT.write_bytes(vmt_bytes)
    GAME_VMT.write_bytes(vmt_bytes)

    audit = {
        "round": "R246",
        "map": "island_c2",
        "change": "island_sand -> island_damp (wet sand, R133 c3 verified)",
        "method": "BSP TEXDATA_STRING_DATA equal-length replacement; no compile, no geometry/entity/NAV change",
        "backup": str(BACKUP),
        "bsp": {
            "bytes": len(final),
            "sha_before": sha(raw),
            "sha_after": sha(final),
            "texdata_string_data_lump": idx,
            "occurrences": count,
            "changed_lumps": changed,
            "size_unchanged": len(final) == len(raw),
        },
        "vmf": {
            "bytes": len(vmf2),
            "sha_before": sha(vmf),
            "sha_after": sha(vmf2),
            "occurrences": vmf_count,
            "size_unchanged": len(vmf2) == len(vmf),
        },
        "game_bsp": {
            "bytes": GAME_BSP.stat().st_size,
            "sha256": sha(GAME_BSP.read_bytes()),
            "matches_source": sha(GAME_BSP.read_bytes()) == sha(final),
        },
        "material": {
            "vmt": VMT_NAME,
            "vmt_bytes": len(vmt_bytes),
            "vmt_sha256": sha(vmt_bytes),
            "source_copy": str(SRC_VMT),
            "game_copy": str(GAME_VMT),
            "already_in_pack": VMT_NAME in pack.filenames(),
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
