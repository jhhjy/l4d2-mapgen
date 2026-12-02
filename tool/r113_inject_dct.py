# -*- coding: utf-8 -*-
"""R113：把测试图原生生成的 stringtable 词典补进 island_c3。

输入：r113_dct_test.bsp 里由引擎生成的 stringtable_dictionary.dct。
处理：把 3 处 r113_dct_test 路径改成 island_c3，再替换目标 BSP 的 PAKFILE。
保证：除 PAKFILE 外所有 BSP lump 逐字节不变；不重编几何/光照。
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
TEST_BSP = GAME / "maps" / "r113_dct_test.bsp"
TARGET_BSP = ROOT / "maps" / "campaign" / "island_c3.bsp"
OUT_BSP = ROOT / "maps" / "campaign" / "_r113_island_c3_dct.bsp"
OUT_DCT = ROOT / "maps" / "r113_island_c3_stringtable.dct"
AUDIT = ROOT / "reports" / "r113_dct_inject_audit.json"
DCT_NAME = "stringtable_dictionary.dct"


def sha(data: bytes) -> str:
    """返回大写 SHA256，便于报告引用。"""
    return hashlib.sha256(data).hexdigest().upper()


def lumps_snapshot(bsp: BSP) -> dict[str, tuple[int, str]]:
    """记录所有 BSP lump 的大小和哈希。"""
    result = {}
    for name in dir(BSP_LUMPS):
        if not name.isupper():
            continue
        lump = getattr(BSP_LUMPS, name)
        try:
            data = bytes(bsp.lumps[lump].data)
        except Exception:
            continue
        result[name] = (len(data), sha(data))
    return result


def read_dct(bsp_path: Path) -> bytes:
    """从 BSP 的 PAKFILE 中读取 stringtable_dictionary.dct。"""
    bsp = BSP(str(bsp_path))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        return z.read(DCT_NAME)


def main() -> int:
    """生成专用 dct，注入目标 BSP，并输出审计。"""
    if not TEST_BSP.exists() or not TARGET_BSP.exists():
        raise SystemExit("缺少测试 BSP 或目标 BSP")

    original_dct = read_dct(TEST_BSP)
    if original_dct.count(b"r113_dct_test") != 3:
        raise RuntimeError("测试图路径出现次数不是预期的 3")
    patched_dct = original_dct.replace(b"r113_dct_test", b"island_c3")
    if b"r113_dct_test" in patched_dct:
        raise RuntimeError("仍有测试图路径残留")
    if patched_dct.count(b"maps/island_c3.bsp") != 2 or patched_dct.count(b"maps/island_c3.nav") != 1:
        raise RuntimeError("island_c3 路径替换结果异常")
    OUT_DCT.write_bytes(patched_dct)

    target = BSP(str(TARGET_BSP))
    before = lumps_snapshot(target)
    old_pak = bytes(target.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(old_pak)) as z:
        names = z.namelist()
        payloads = {name: z.read(name) for name in names}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for name in names:
            if name == DCT_NAME:
                continue
            zout.writestr(name, payloads[name], compress_type=zipfile.ZIP_STORED)
        zout.writestr(DCT_NAME, patched_dct, compress_type=zipfile.ZIP_STORED)

    target.lumps[BSP_LUMPS.PAKFILE].data = buf.getvalue()
    target.save(str(OUT_BSP))
    after_bsp = BSP(str(OUT_BSP))
    after = lumps_snapshot(after_bsp)

    non_pak_diffs = []
    for name in before:
        if name == "PAKFILE":
            continue
        if before[name] != after.get(name):
            non_pak_diffs.append(name)

    with zipfile.ZipFile(io.BytesIO(bytes(after_bsp.lumps[BSP_LUMPS.PAKFILE].data))) as z:
        entries = sorted(z.namelist())
        injected = z.read(DCT_NAME)
    if sha(injected) != sha(patched_dct):
        raise RuntimeError("注入后的 dct 哈希不一致")
    if non_pak_diffs:
        raise RuntimeError(f"非 PAKFILE lump 被改动: {non_pak_diffs}")

    result = {
        "round": "R113",
        "map": "island_c3",
        "change": "native stringtable_dictionary.dct generated on disposable byte-identical map copy; injected into final BSP PAKFILE only",
        "source_test_bsp": str(TEST_BSP),
        "target_bsp": str(TARGET_BSP),
        "out_bsp": str(OUT_BSP),
        "dct_path": str(OUT_DCT),
        "dct_bytes": len(patched_dct),
        "dct_sha256": sha(patched_dct),
        "dct_path_replacements": 3,
        "bsp": {
            "old_bytes": TARGET_BSP.stat().st_size,
            "new_bytes": OUT_BSP.stat().st_size,
            "old_sha256": sha(TARGET_BSP.read_bytes()),
            "new_sha256": sha(OUT_BSP.read_bytes()),
            "pak_entries_before": names,
            "pak_entries_after": entries,
            "non_pakfile_lump_diffs": non_pak_diffs,
        },
        "all_non_pak_lumps_identical": not non_pak_diffs,
    }
    AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
