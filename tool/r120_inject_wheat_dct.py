# -*- coding: utf-8 -*-
"""R120：把 wheat_c1/c3 的原生 DCT 注入项目 BSP。

复用 R119 已验证的读取/路径回填/PAKFILE 重建/单 lump 原始替换函数；
测试图是项目 BSP 的字节拷贝，引擎生成 DCT 后只抽取词典。
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

# 复用 R119 的纯函数；导入不会执行它的 main。
import sys
ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import (  # noqa: E402
    read_test_dct,
    rewrite_dct_paths,
    rebuild_pak,
    patch_one_raw_lump,
    read_blobs,
    sha_bytes,
    sha_path,
)

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r120_wheat_dct_backup_20261128-145503"
DCT_NAME = "stringtable_dictionary.dct"
AUDIT = ROOT / "reports" / "r120_wheat_dct_inject_audit.json"

MAPS = [
    {
        "name": "wheat_c1",
        "test_stem": "r120_dct_wheat_c1",
        "old_sha": "7B38BA4C44FDBFCF731BAFF7A6E1576C8E155E91065DE61DCEC4E75A4A649423",
    },
    {
        "name": "wheat_c3",
        "test_stem": "r120_dct_wheat_c3",
        "old_sha": "8A633C52C877324B3873F059286AB62FA6F501785D2DC1CDF6F869DC434900BF",
    },
]


def process(item: dict) -> dict:
    """对一张麦田图执行 DCT 注入。"""
    name = item["name"]
    target = ROOT / "maps" / "campaign" / f"{name}.bsp"
    out = ROOT / "maps" / "campaign" / f"_r120_{name}_dct.bsp"
    dct_out = ROOT / "maps" / f"r120_{name}_stringtable.dct"
    test_bsp = GAME / "maps" / f"{item['test_stem']}.bsp"

    if not target.exists() or not test_bsp.exists():
        raise SystemExit(f"{name} 缺少项目/测试 BSP")
    if sha_path(target) != item["old_sha"]:
        raise SystemExit(f"{name} 当前 BSP 哈希不是 R120 备份版本")

    dct = read_test_dct(test_bsp)
    patched = rewrite_dct_paths(dct, item["test_stem"], name)
    dct_out.write_bytes(patched)

    old_raw, old_blobs, old_rev = read_blobs(target)
    target_bsp = BSP(str(target))
    old_pak = bytes(target_bsp.lumps[BSP_LUMPS.PAKFILE].data)
    new_pak, old_names, new_names = rebuild_pak(old_pak, patched)

    _ver, _old_entries, _new_entries = patch_one_raw_lump(
        target, new_pak, BSP_LUMPS.PAKFILE.value, out
    )
    after_raw, after_blobs, after_rev = read_blobs(out)
    if after_rev != old_rev:
        raise RuntimeError(f"{name} map revision 被改动")
    diffs = [
        i for i in range(64)
        if i != BSP_LUMPS.PAKFILE.value and old_blobs[i] != after_blobs[i]
    ]
    if diffs:
        raise RuntimeError(f"{name} 非 PAKFILE lump 被改动: {diffs}")

    loaded = BSP(str(out))
    pak = bytes(loaded.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(__import__("io").BytesIO(pak)) as z:
        names = z.namelist()
        got = z.read(DCT_NAME)
    if names != new_names or got != patched:
        raise RuntimeError(f"{name} 输出 PAKFILE 校验失败")
    if patched.count(f"maps/{name}.bsp".encode("ascii")) != 2:
        raise RuntimeError(f"{name} dct 正式路径计数异常")
    if item["test_stem"].encode("ascii") in patched or b"r120_dct_" in patched:
        raise RuntimeError(f"{name} dct 仍有测试图名")

    shutil.copy2(out, target)
    return {
        "map": name,
        "test_bsp": str(test_bsp),
        "target_bsp": str(target),
        "out_bsp": str(out),
        "dct_path": str(dct_out),
        "dct": {
            "bytes": len(patched),
            "sha256": sha_bytes(patched),
            "test_path_count": dct.count(f"maps/{item['test_stem']}".encode("ascii")),
            "target_bsp_path_count": patched.count(f"maps/{name}.bsp".encode("ascii")),
            "nav_path_count": patched.count(f"maps/{name}.nav".encode("ascii")),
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
    }


def main() -> int:
    """执行两张图的注入并写审计。"""
    if not BACKUP.exists():
        raise SystemExit(f"缺少 R120 备份: {BACKUP}")
    results = [process(item) for item in MAPS]
    audit = {
        "round": "R120",
        "maps": [r["map"] for r in results],
        "change": "native dct generated for wheat_c1/c3; only PAKFILE replaced in project BSPs",
        "backup": str(BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
