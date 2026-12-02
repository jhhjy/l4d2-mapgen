# -*- coding: utf-8 -*-
"""R120b：用引擎在真实麦田图上自动保存的 DCT 修正 c1/c3。

测试图生成的 DCT 没有 nav 路径，进图触发
`CModelLoader::FindModel: NULL name`。改用 Before 进图时引擎写进
游戏 loose BSP 的原生 DCT（含 bsp 2 次 + nav 1 次），只替换项目 BSP 的 PAKFILE。
"""
from __future__ import annotations

import io
import json
import shutil
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

import sys
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import (  # noqa: E402
    rebuild_pak,
    patch_one_raw_lump,
    read_blobs,
    sha_bytes,
    sha_path,
)

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
SOURCE_BACKUP = ROOT / "maps" / "r120_wheat_dct_backup_20261128-145503"
FIX_BACKUP = ROOT / "maps" / "r120_wheat_dct_autofix_20261128-150856"
DCT_NAME = "stringtable_dictionary.dct"
AUDIT = ROOT / "reports" / "r120_wheat_dct_autofix_audit.json"

MAPS = [
    {"name": "wheat_c1", "old_sha": "D09919AB6B89C64E3441220DC13E839DE43495E656A0899EC51C2480B6B26345"},
    {"name": "wheat_c3", "old_sha": "A80105A5E81B7F8EBC50D77AF6C16628E07358D3CC6C8FEC3BC2D18DA7BA3893"},
]


def main() -> int:
    """抽出自动保存的 DCT，替换项目 BSP，并逐项校验。"""
    if not SOURCE_BACKUP.exists() or not FIX_BACKUP.exists():
        raise SystemExit("缺少 R120 源备份或修正前备份")
    results = []
    for item in MAPS:
        name = item["name"]
        target = ROOT / "maps" / "campaign" / f"{name}.bsp"
        out = ROOT / "maps" / "campaign" / f"_r120b_{name}_dct.bsp"
        dct_out = ROOT / "maps" / f"r120b_{name}_stringtable.dct"
        auto_bsp = SOURCE_BACKUP / f"{name}_game_before.bsp"
        if not target.exists() or not auto_bsp.exists():
            raise SystemExit(f"{name} 缺少目标或自动保存 BSP")
        if sha_path(target) != item["old_sha"]:
            raise SystemExit(f"{name} 当前 BSP 哈希不是修正前版本")

        auto = BSP(str(auto_bsp))
        auto_pak = bytes(auto.lumps[BSP_LUMPS.PAKFILE].data)
        with zipfile.ZipFile(io.BytesIO(auto_pak)) as z:
            if DCT_NAME not in z.namelist():
                raise RuntimeError(f"{name} 自动保存 BSP 没有 dct")
            dct = z.read(DCT_NAME)
        # 真实麦田自动保存词典：bsp 2 次 + nav 1 次。
        if dct.count(f"maps/{name}.bsp".encode("ascii")) != 2:
            raise RuntimeError(f"{name} 自动 dct bsp 计数异常")
        if dct.count(f"maps/{name}.nav".encode("ascii")) != 1:
            raise RuntimeError(f"{name} 自动 dct nav 计数异常")
        dct_out.write_bytes(dct)

        target_bsp = BSP(str(target))
        old_pak = bytes(target_bsp.lumps[BSP_LUMPS.PAKFILE].data)
        new_pak, old_names, new_names = rebuild_pak(old_pak, dct)
        old_raw, old_blobs, old_rev = read_blobs(target)
        _v, _oe, _ne = patch_one_raw_lump(
            target, new_pak, BSP_LUMPS.PAKFILE.value, out
        )
        after_raw, after_blobs, after_rev = read_blobs(out)
        diffs = [
            i for i in range(64)
            if i != BSP_LUMPS.PAKFILE.value and old_blobs[i] != after_blobs[i]
        ]
        if diffs or after_rev != old_rev:
            raise RuntimeError(f"{name} 非 PAKFILE lump/revision 被改动: {diffs}")
        loaded = BSP(str(out))
        with zipfile.ZipFile(io.BytesIO(bytes(loaded.lumps[BSP_LUMPS.PAKFILE].data))) as z:
            names = z.namelist()
            got = z.read(DCT_NAME)
        if names != new_names or got != dct:
            raise RuntimeError(f"{name} 输出 PAKFILE 校验失败")

        shutil.copy2(out, target)
        results.append({
            "map": name,
            "auto_bsp": str(auto_bsp),
            "target_bsp": str(target),
            "out_bsp": str(out),
            "dct_path": str(dct_out),
            "dct": {
                "bytes": len(dct),
                "sha256": sha_bytes(dct),
                "bsp_path_count": dct.count(f"maps/{name}.bsp".encode("ascii")),
                "nav_path_count": dct.count(f"maps/{name}.nav".encode("ascii")),
                "test_path_residue": b"r120_dct_" in dct,
            },
            "bsp": {
                "old_bytes": len(old_raw),
                "new_bytes": out.stat().st_size,
                "old_sha256": sha_bytes(old_raw),
                "new_sha256": sha_path(target),
                "pak_entries_before": old_names,
                "pak_entries_after": names,
                "non_pakfile_lump_diffs": diffs,
                "map_revision_preserved": after_rev == old_rev,
            },
            "all_non_pak_lumps_identical": not diffs,
        })

    audit = {
        "round": "R120b",
        "maps": [r["map"] for r in results],
        "change": "replace test-generated dct with engine autosaved dct containing nav path; only PAKFILE touched",
        "source_backup": str(SOURCE_BACKUP),
        "fix_backup": str(FIX_BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
