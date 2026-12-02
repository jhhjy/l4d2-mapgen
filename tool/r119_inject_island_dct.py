# -*- coding: utf-8 -*-
"""R119：把引擎原生生成的 stringtable_dictionary.dct 注入 island_c1/c2。

为什么这样做：
- c1/c2 的 PAKFILE 里没有 stringtable_dictionary.dct，console 会报
  missing stringtable dictionary，并带 This map is not final。
- 词典不是普通 BSP lump，它位于 BSP 末尾 PAKFILE（ZIP）里的一个条目。
- 本脚本不用 BSP.save()，而是只改 PAKFILE 的原始 ZIP 字节，再按
  L4D2 头重排 64 个 lump；除 PAKFILE 外，其它 lump 的原始字节保持逐字节不变。
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r119_island_dct_backup_20261128-144441"
DCT_NAME = "stringtable_dictionary.dct"
HEADER_SIZE = 8 + 64 * 16
REVISION_OFFSET = HEADER_SIZE

# 本轮要处理的两张图；测试图名由生成阶段固定。
MAPS = [
    {
        "name": "island_c1",
        "test_stem": "r119_dct_c1",
        "old_bsp": ROOT / "maps" / "campaign" / "island_c1.bsp",
        "out_bsp": ROOT / "maps" / "campaign" / "_r119_island_c1_dct.bsp",
        "out_dct": ROOT / "maps" / "r119_island_c1_stringtable.dct",
        "old_sha": "417FA2430B4D1D71A65946FC6449CA576B4D5C0AFAE534C2FFA07C29411F7E4D",
    },
    {
        "name": "island_c2",
        "test_stem": "r119_dct_c2",
        "old_bsp": ROOT / "maps" / "campaign" / "island_c2.bsp",
        "out_bsp": ROOT / "maps" / "campaign" / "_r119_island_c2_dct.bsp",
        "out_dct": ROOT / "maps" / "r119_island_c2_stringtable.dct",
        "old_sha": "4574071A0443B5830C1E16B0C9AAE4E85DF754F93003C86B6F68D95DB262F4F2",
    },
]
AUDIT = ROOT / "reports" / "r119_island_dct_inject_audit.json"


def sha_bytes(data: bytes) -> str:
    """返回大写 SHA256；用于证明注入前后只改了预期内容。"""
    return hashlib.sha256(data).hexdigest().upper()


def sha_path(path: Path) -> str:
    """返回文件完整 SHA256。"""
    return sha_bytes(path.read_bytes())


def read_header(data: bytes) -> tuple[int, list[tuple[int, int, int, int]], bytes]:
    """读取 L4D2 BSP 头：VBSP/版本 + 64 个 lump + 4 字节 map revision。"""
    if data[:4] != b"VBSP":
        raise RuntimeError("不是 VBSP 文件")
    version = struct.unpack_from("<i", data, 4)[0]
    entries = []
    for i in range(64):
        entries.append(struct.unpack_from("<iiii", data, 8 + i * 16))
    revision = data[REVISION_OFFSET:REVISION_OFFSET + 4]
    return version, entries, revision


def read_blobs(path: Path) -> tuple[bytes, list[bytes], bytes]:
    """按 BSP 头读取 64 个 lump 的原始字节，不触发 srctools 的解析缓存。"""
    data = path.read_bytes()
    _version, entries, revision = read_header(data)
    blobs = [data[off:off + length] for _ver, off, length, _uncomp in entries]
    return data, blobs, revision


def align4(value: int) -> int:
    """按 4 字节对齐；BSP 的 lump 起点必须对齐。"""
    return value + (-value % 4)


def patch_one_raw_lump(old_path: Path, new_blob: bytes, lump_index: int, out_path: Path) -> tuple:
    """只替换一个 lump 的原始字节，重建 BSP 头；其它 lump 原始数据逐段复制。"""
    old_data, blobs, revision = read_blobs(old_path)
    version, entries, _revision = read_header(old_data)
    if len(blobs) != 64:
        raise RuntimeError("BSP lump 数量不是 64")
    blobs[lump_index] = new_blob

    header_size = HEADER_SIZE
    offset = header_size + 4
    new_entries = []
    for idx, (old_entry, blob) in enumerate(zip(entries, blobs)):
        lump_ver, _old_off, _old_len, uncomp = old_entry
        if offset % 4:
            offset += 4 - (offset % 4)
        # PAKFILE 是未压缩 ZIP；其它 lump 保留原 uncomp 标记。
        new_entries.append((lump_ver, offset, len(blob), 0 if idx == lump_index else uncomp))
        offset += len(blob)

    out = bytearray(b"VBSP" + struct.pack("<i", version))
    for lump_ver, off, length, uncomp in new_entries:
        out += struct.pack("<iiii", lump_ver, off, length, uncomp)
    out += b"\0" * (header_size - len(out))
    out += revision
    for idx, (_ver, off, _length, _uncomp) in enumerate(new_entries):
        if len(out) < off:
            out += b"\0" * (off - len(out))
        out += blobs[idx]
    out_path.write_bytes(bytes(out))
    return version, entries, new_entries


def read_test_dct(test_bsp: Path) -> bytes:
    """从测试 BSP 的 PAKFILE 读取引擎生成的 dct。"""
    bsp = BSP(str(test_bsp))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        if DCT_NAME not in z.namelist():
            raise RuntimeError(f"{test_bsp} 没有生成 {DCT_NAME}")
        return z.read(DCT_NAME)


def rewrite_dct_paths(dct: bytes, test_stem: str, map_name: str) -> bytes:
    """把测试图路径改回正式图路径，并做严格计数校验。"""
    test_token = f"maps/{test_stem}".encode("ascii")
    target_token = f"maps/{map_name}".encode("ascii")
    test_count = dct.count(test_token)
    if test_count != 2:
        raise RuntimeError(f"{map_name} 测试路径出现 {test_count} 次，预期 2 次")
    patched = dct.replace(test_token, target_token)
    if test_token in patched:
        raise RuntimeError(f"{map_name} 仍有测试图路径残留")
    if patched.count(target_token) != 2:
        raise RuntimeError(f"{map_name} 正式路径计数异常")
    return patched


def rebuild_pak(old_pak: bytes, dct: bytes) -> tuple[bytes, list[str], list[str]]:
    """重建 PAKFILE：保留所有原条目，把 dct 作为最后一条 ZIP_STORED 追加。"""
    with zipfile.ZipFile(io.BytesIO(old_pak)) as z:
        old_names = z.namelist()
        payloads = {name: z.read(name) for name in old_names}

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
        for name in old_names:
            if name == DCT_NAME:
                continue
            zout.writestr(name, payloads[name], compress_type=zipfile.ZIP_STORED)
        zout.writestr(DCT_NAME, dct, compress_type=zipfile.ZIP_STORED)

    with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as z:
        new_names = z.namelist()
        got = z.read(DCT_NAME)
    if got != dct:
        raise RuntimeError("重建后的 PAKFILE dct 哈希不一致")
    if new_names[:-1] != [n for n in old_names if n != DCT_NAME]:
        raise RuntimeError("PAKFILE 原条目顺序被改动")
    return buf.getvalue(), old_names, new_names


def process_map(item: dict) -> dict:
    """处理一张图：生成词典路径改写、PAKFILE 注入、审计和落盘。"""
    map_name = item["name"]
    old_bsp = item["old_bsp"]
    out_bsp = item["out_bsp"]
    out_dct = item["out_dct"]
    test_bsp = GAME / "maps" / f"{item['test_stem']}.bsp"

    if not old_bsp.exists() or not test_bsp.exists():
        raise SystemExit(f"{map_name} 缺少目标 BSP 或测试 BSP")
    if sha_path(old_bsp) != item["old_sha"]:
        raise SystemExit(f"{map_name} 当前 BSP 与 R118 预期哈希不一致，停止注入")

    dct = read_test_dct(test_bsp)
    patched_dct = rewrite_dct_paths(dct, item["test_stem"], map_name)
    out_dct.write_bytes(patched_dct)

    target = BSP(str(old_bsp))
    old_pak = bytes(target.lumps[BSP_LUMPS.PAKFILE].data)
    new_pak, old_names, new_names = rebuild_pak(old_pak, patched_dct)

    old_raw, old_blobs, old_revision = read_blobs(old_bsp)
    old_size = old_bsp.stat().st_size
    old_sha = sha_bytes(old_raw)
    if old_sha != item["old_sha"]:
        raise RuntimeError(f"{map_name} 目标 BSP 二次哈希不一致")

    _ver, old_entries, _rev = read_header(old_raw)
    _v, before_entries, new_entries = patch_one_raw_lump(
        old_bsp, new_pak, BSP_LUMPS.PAKFILE.value, out_bsp
    )
    new_size = out_bsp.stat().st_size
    new_sha = sha_path(out_bsp)

    # 读回输出 BSP，逐 lump 比较：PAKFILE 以外的原始字节必须完全一致。
    after_raw, after_blobs, after_revision = read_blobs(out_bsp)
    if after_revision != old_revision:
        raise RuntimeError(f"{map_name} map revision 被改动")
    non_pak_diffs = [
        i for i in range(64)
        if i != BSP_LUMPS.PAKFILE.value and old_blobs[i] != after_blobs[i]
    ]
    if non_pak_diffs:
        raise RuntimeError(f"{map_name} 非 PAKFILE lump 被改动: {non_pak_diffs}")

    loaded = BSP(str(out_bsp))
    pak = bytes(loaded.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        names = z.namelist()
        got_dct = z.read(DCT_NAME)
    if names != new_names or got_dct != patched_dct:
        raise RuntimeError(f"{map_name} 输出 PAKFILE 校验失败")
    # 路径计数：2 个 bsp；本轮测试图没有生成 nav，不伪造 nav 条目。
    path_bsp = f"maps/{map_name}.bsp".encode("ascii")
    if patched_dct.count(path_bsp) != 2 or b"r119_dct_" in patched_dct:
        raise RuntimeError(f"{map_name} 输出 dct 路径残留/计数异常")

    # 只有全部校验通过后才覆盖正式 BSP；备份已在生成阶段完成。
    shutil.copy2(out_bsp, old_bsp)
    game_bsp = GAME / "maps" / f"{map_name}.bsp"
    # 游戏 loose 由重打脚本在 VPK 通过后统一同步，避免半成品进游戏目录。

    return {
        "map": map_name,
        "test_bsp": str(test_bsp),
        "target_bsp": str(old_bsp),
        "out_bsp": str(out_bsp),
        "dct_path": str(out_dct),
        "dct": {
            "bytes": len(patched_dct),
            "sha256": sha_bytes(patched_dct),
            "test_path_count": dct.count(f"maps/{item['test_stem']}".encode("ascii")),
            "target_bsp_path_count": patched_dct.count(path_bsp),
            "nav_path_count": patched_dct.count(f"maps/{map_name}.nav".encode("ascii")),
        },
        "bsp": {
            "old_bytes": old_size,
            "new_bytes": new_size,
            "old_sha256": old_sha,
            "new_sha256": new_sha,
            "pak_entries_before": old_names,
            "pak_entries_after": names,
            "non_pakfile_lump_diffs": non_pak_diffs,
            "map_revision_preserved": after_revision == old_revision,
        },
        "all_non_pak_lumps_identical": not non_pak_diffs,
        "game_bsp_pending_vpk": str(game_bsp),
    }


def main() -> int:
    """执行 c1/c2 注入并输出一份总审计。"""
    if not BACKUP.exists():
        raise SystemExit(f"缺少 R119 备份目录: {BACKUP}")
    results = [process_map(item) for item in MAPS]
    audit = {
        "round": "R119",
        "maps": [r["map"] for r in results],
        "change": "native stringtable_dictionary.dct generated per map and injected into BSP PAKFILE only",
        "backup": str(BACKUP),
        "results": results,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
