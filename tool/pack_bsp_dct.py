# -*- coding: utf-8 -*-
"""给自定义 L4D2 BSP 补 stringtable_dictionary.dct。

背景：
  * vbsp/vrad 生成的测试 BSP 没有 .dct，进游戏会打印
    "Map xxx missing stringtable dictionary, don't ship this way!!!"。
  * 这个脚本从一张已知带 .dct 的旧 BSP 里取出字典，追加到目标 BSP 的 PAK，
    并同步更新 BSP 头第 40 个 lump 的 length；不动几何/光照。
  * 只处理 BSP v20/v21；PAK 必须是最后一个 lump（本工程测试图满足）。

用法：
    python tool/pack_bsp_dct.py <目标.bsp> [来源.bsp]
"""
from __future__ import annotations

import io
import shutil
import struct
import sys
import zipfile
from pathlib import Path

DCT = "stringtable_dictionary.dct"


def read_pak(raw: bytes) -> tuple[int, int, zipfile.ZipFile]:
    """读取 BSP 头里的 PAK lump，返回 (offset, length, ZipFile)。"""
    if raw[:4] != b"VBSP":
        raise ValueError("不是 VBSP 文件")
    off, length = struct.unpack_from("<ii", raw, 12 + 40 * 16)
    return off, length, zipfile.ZipFile(io.BytesIO(raw[off:off + length]))


def main() -> int:
    """读取来源 dct，重打目标 BSP 的 PAK，写回目标。"""
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    target = Path(sys.argv[1])
    source = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(
        r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\elevator_test3.bsp"
    )
    if not target.exists() or not source.exists():
        raise FileNotFoundError("目标或来源 BSP 不存在")

    target_raw = target.read_bytes()
    off, length, target_zip = read_pak(target_raw)
    if DCT in target_zip.namelist():
        print(f"{target.name}: 已有 {DCT}，跳过")
        return 0

    source_raw = source.read_bytes()
    _, _, source_zip = read_pak(source_raw)
    if DCT not in source_zip.namelist():
        raise ValueError(f"来源 BSP 没有 {DCT}")
    dct = source_zip.read(DCT)

    # 保留目标原有 cubemap 等资源，再追加 dct。
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
        for name in target_zip.namelist():
            out.writestr(target_zip.getinfo(name), target_zip.read(name))
        out.writestr(zipfile.ZipInfo(DCT), dct)
    new_pak = buf.getvalue()

    # 目标 PAK 在文件尾：截到 PAK 起点，更新 length，再追加新 PAK。
    backup = target.with_suffix(target.suffix + ".bak_nodct")
    if not backup.exists():
        shutil.copy2(target, backup)
    head = bytearray(target_raw[:off])
    struct.pack_into("<i", head, 12 + 40 * 16 + 4, len(new_pak))
    target.write_bytes(bytes(head) + new_pak)
    print(f"{target.name}: 已补 {DCT} {len(dct)} B，BSP {len(target_raw)} -> {len(head) + len(new_pak)} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
