# -*- coding: utf-8 -*-
"""R120c：修正 wheat_c1/c3 的 GAME_LUMP 绝对 file_off 偏移。

我们重排 BSP 时把 GAME_LUMP 从原始偏移移动了几字节；其内部 file_off
是绝对文件偏移，必须按 offset 差平移，否则静态道具模型名解析成 NULL。
本脚本只改 GAME_LUMP 内部偏移，PAKFILE/DCT 和几何数据不动。
"""
from __future__ import annotations

import io
import json
import shutil
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

import sys
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import (  # noqa: E402
    read_blobs,
    patch_one_raw_lump,
    sha_bytes,
    sha_path,
)
from r116_island_c1_planter_fix_v2 import shift_game_lump_offsets  # noqa: E402

SOURCE_BACKUP = ROOT / "maps" / "r120_wheat_dct_backup_20261128-145503"
FIX_BACKUP = ROOT / "maps" / "r120_wheat_gamelump_backup_20261128-151124"
AUDIT = ROOT / "reports" / "r120_wheat_gamelump_fix_audit.json"

MAPS = [
    {"name": "wheat_c1", "old_sha": "BA241E48715496DA5DE50362B6AD72D90AB1E9A94A491A006900197D2BC0F0FD"},
    {"name": "wheat_c3", "old_sha": "317084E3EE5BD51826B78076AF2C4305AFF508BF115758C4E375040B7EC9DADA"},
]


def main() -> int:
    """修 GAME_LUMP 内部偏移并校验 BSP 静态道具可解析。"""
    if not SOURCE_BACKUP.exists() or not FIX_BACKUP.exists():
        raise SystemExit("缺少 R120 源/修复前备份")
    results = []
    for item in MAPS:
        name = item["name"]
        target = ROOT / "maps" / "campaign" / f"{name}.bsp"
        original = SOURCE_BACKUP / f"{name}.bsp"
        out = ROOT / "maps" / "campaign" / f"_r120c_{name}_gamelump.bsp"

        if not target.exists() or not original.exists():
            raise SystemExit(f"{name} 缺少目标/原始 BSP")
        if sha_path(target) != item["old_sha"]:
            raise SystemExit(f"{name} 当前 BSP 不是修正前版本")

        old_raw, old_blobs, old_rev = read_blobs(target)
        orig_raw, orig_blobs, _orig_rev = read_blobs(original)
        old_entry = None
        orig_entry = None
        for i in range(64):
            pass
        # 直接从头部取两个偏移；GAME_LUMP 索引 35。
        def entry_offset(data: bytes, idx: int) -> int:
            return struct.unpack_from("<i", data, 8 + idx * 16 + 4)[0]

        old_off = entry_offset(old_raw, BSP_LUMPS.GAME_LUMP.value)
        orig_off = entry_offset(orig_raw, BSP_LUMPS.GAME_LUMP.value)
        delta = old_off - orig_off
        if delta == 0:
            raise RuntimeError(f"{name} GAME_LUMP 偏移没有变化，状态异常")
        if old_blobs[BSP_LUMPS.GAME_LUMP.value] != orig_blobs[BSP_LUMPS.GAME_LUMP.value]:
            raise RuntimeError(f"{name} GAME_LUMP 原始数据已不是备份版本")

        shifted = shift_game_lump_offsets(
            old_blobs[BSP_LUMPS.GAME_LUMP.value], delta
        )
        _v, _oe, _ne = patch_one_raw_lump(
            target, shifted, BSP_LUMPS.GAME_LUMP.value, out
        )
        after_raw, after_blobs, after_rev = read_blobs(out)
        diffs = [
            i for i in range(64)
            if i not in (BSP_LUMPS.GAME_LUMP.value,)
            and old_blobs[i] != after_blobs[i]
        ]
        if diffs or after_rev != old_rev:
            raise RuntimeError(f"{name} 非 GAME_LUMP 数据/revision 被改动: {diffs}")

        # srctools 读 props 是静态道具模型字典的健康检查；旧版会 unpack 失败。
        loaded = BSP(str(out))
        props = loaded.props
        if not props:
            raise RuntimeError(f"{name} props 解析为空")
        if any(not p.model for p in props):
            raise RuntimeError(f"{name} 仍有空模型名")
        with zipfile.ZipFile(io.BytesIO(bytes(loaded.lumps[BSP_LUMPS.PAKFILE].data))) as z:
            if "stringtable_dictionary.dct" not in z.namelist():
                raise RuntimeError(f"{name} DCT 丢失")

        shutil.copy2(out, target)
        results.append({
            "map": name,
            "target_bsp": str(target),
            "out_bsp": str(out),
            "game_lump": {
                "old_file_offset": old_off,
                "original_file_offset": orig_off,
                "delta_bytes": delta,
                "old_bytes": len(old_blobs[BSP_LUMPS.GAME_LUMP.value]),
                "new_bytes": len(shifted),
                "old_sha256": sha_bytes(old_blobs[BSP_LUMPS.GAME_LUMP.value]),
                "new_sha256": sha_bytes(shifted),
                "props_parsed": len(props),
                "empty_models": sum(1 for p in props if not p.model),
            },
            "bsp": {
                "old_bytes": len(old_raw),
                "new_bytes": out.stat().st_size,
                "old_sha256": sha_path(target),
                "new_sha256": sha_path(out),
                "non_gamelump_lump_diffs": diffs,
                "map_revision_preserved": after_rev == old_rev,
            },
        })

    audit = {
        "round": "R120c",
        "maps": [r["map"] for r in results],
        "change": "shift GAME_LUMP internal absolute file_off by BSP layout delta; DCT/PAKFILE preserved",
        "source_backup": str(SOURCE_BACKUP),
        "fix_backup": str(FIX_BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
