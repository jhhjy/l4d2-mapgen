# -*- coding: utf-8 -*-
"""R248：island_c1 湿沙材质切换（复用 R246 c2 与 R133 c3 已验证方案）。

只替换 BSP 的 TEXDATA_STRING_DATA 材质字符串和 VMF 的 brushes 材质引用；
不改几何、实体、NAV、HDR、PVS、天气、海面，不编译。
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
BACKUP = Path(r"D:\L4D2_Work\r248_island_c1_wetsand_20261201-104622")
VMF = MAPS / "campaign" / "island_c1.vmf"
BSP = MAPS / "campaign" / "island_c1.bsp"
GAME_BSP = GAME / "maps" / "island_c1.bsp"
PACK = MAPS / "island_campaign.vpk"
VMT_NAME = "materials/coord2map/island_damp.vmt"
SRC_VMT = ROOT / "materials" / "coord2map" / "island_damp.vmt"
GAME_VMT = GAME / "materials" / "coord2map" / "island_damp.vmt"
OUT = ROOT / "reports" / "r248_island_c1_wetsand_patch.json"

OLD_NAME = b"coord2map/island_sand\x00"
NEW_NAME = b"coord2map/island_damp\x00"
OLD_TEXT = b"coord2map/island_sand"
NEW_TEXT = b"coord2map/island_damp"
LH = 12
LUMPS = 64
EXPECT_BSP_SHA = "C2C2716A01F775A3916950CBE0F7911F162C203FBA4DD4678C4EB7F5941265B8"
EXPECT_BSP_BYTES = 19_884_764
EXPECT_VMF_SHA = "06CBAFD10831673EFF2C279F973C5F8622D58660F242DDB7AD4CA6FA6B4B016B"
EXPECT_VMF_REFS = 5_520


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """执行等长材质替换并写审计。"""
    if not BACKUP.exists():
        raise RuntimeError("R248 备份缺失")
    raw = BSP.read_bytes()
    if len(raw) != EXPECT_BSP_BYTES or sha(raw) != EXPECT_BSP_SHA:
        raise RuntimeError("BSP 不是 R235 终版，拒绝改动")
    if NEW_NAME in raw:
        raise RuntimeError("BSP 已含 island_damp，拒绝重复替换")

    hdr = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(LUMPS)]
    idx = BSP_LUMPS.TEXDATA_STRING_DATA.value
    off, length = hdr[idx][0], hdr[idx][1]
    blob = raw[off:off + length]
    count = blob.count(OLD_NAME)
    if count != 1:
        raise RuntimeError(f"BSP 字符串表 island_sand 数量不是 1：{count}")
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
    if len(vmf) == 0 or sha(vmf) != EXPECT_VMF_SHA:
        raise RuntimeError("VMF 哈希不是 R235 终版")
    if NEW_TEXT in vmf:
        raise RuntimeError("VMF 已含 island_damp，拒绝重复替换")
    vmf_count = vmf.count(OLD_TEXT)
    if vmf_count != EXPECT_VMF_REFS:
        raise RuntimeError(f"VMF island_sand 引用数量异常：{vmf_count}")
    vmf2 = vmf.replace(OLD_TEXT, NEW_TEXT)
    if len(vmf2) != len(vmf):
        raise RuntimeError("VMF 长度变化")

    BSP.write_bytes(final)
    VMF.write_bytes(vmf2)
    shutil.copy2(BSP, GAME_BSP)

    # island_damp.vmt 已在 island_campaign.vpk 内；抽出到工程源和游戏 loose，便于源码交付/本地测试。
    pack = VPK(str(PACK))
    if VMT_NAME not in pack.filenames():
        raise RuntimeError("包内缺少 island_damp.vmt")
    vmt_bytes = pack[VMT_NAME].read()
    SRC_VMT.parent.mkdir(parents=True, exist_ok=True)
    GAME_VMT.parent.mkdir(parents=True, exist_ok=True)
    SRC_VMT.write_bytes(vmt_bytes)
    GAME_VMT.write_bytes(vmt_bytes)

    audit = {
        "round": "R248",
        "map": "island_c1",
        "change": "island_sand -> island_damp (wet sand, R246 c2 + R133 c3 verified)",
        "method": "BSP TEXDATA_STRING_DATA equal-length replacement; VMF brush material replacement; no compile",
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
    audit["pass"] = (
        audit["game_bsp"]["matches_source"]
        and audit["bsp"]["size_unchanged"]
        and audit["vmf"]["size_unchanged"]
        and audit["bsp"]["changed_lumps"] == [idx]
        and audit["material"]["already_in_pack"]
    )
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
