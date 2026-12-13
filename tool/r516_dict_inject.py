# -*- coding: utf-8 -*-
"""R516：把 stringtable 字典注入正式 BSP 的内嵌 PAKFILE。

为什么需要：
  引擎只在「关卡完全卸载」时才把 stringtable 字典写回 BSP
  （engine/networkstringtable.cpp 的 OnBSPFullyUnloaded → WriteDictionaryToBSP）。
  新编译出来的 BSP 天然没有这份字典，首次进图必然先报
  `missing stringtable dictionary`，随后判 NAV 过期并自动 nav_generate。
  只要先把字典固化进 BSP，NAV 头再按「注入后长度」重签，进图就不会再重生成。

做法（与 R121 的 append_dct 一致，但去掉了 srctools 依赖）：
  1. 从「跑过 nav_generate 的 BSP」里读 PAKFILE（lump40），取出
     stringtable_dictionary.dct；
  2. 把目标 BSP 原有 PAKFILE 的全部条目按原顺序重打一遍（ZIP_STORED），
     末尾追加这份 dct；
  3. 把新 PAK 整块追加到目标 BSP 文件末尾，只改 lump40 的 offset/length，
     其它 63 个 lump 一个字节都不动（GAME_LUMP 里的绝对 file_off 因此不会失效）。

注意：因为 BSP 长度变了，NAV 头里的 bsp_size 必须用
  `node tool/r512_nav_patch_bspsize.mjs --nav <a.nav> --bsp <注入后.bsp>` 重签。

用法：
  python tool\\r516_dict_inject.py --dict-bsp <带字典.bsp> --target <正式.bsp> --out <输出.bsp>
输出（供流水线抓取）：
  DICT_INJECT_OK=1 old_bytes=... new_bytes=... dct_bytes=... changed_lumps=40
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

# VBSP 头 = ident(4) + version(4) + 额外 4 字节 + 64 个 lump 描述（每个 16 字节）
# 实测本机 BSP v21 的 lump0 起点是 1036，即 12 + 64*16，故 lump 表从 offset 12 开始。
HEADER_SIZE = 12 + 64 * 16
LUMP_PAK = 40            # PAKFILE
DCT_NAME = "stringtable_dictionary.dct"


def read_header(raw: bytes) -> list[tuple[int, int, int, int]]:
    """读 64 个 lump 描述（fileofs, filelen, version, uncompressed）。"""
    if raw[:4] != b"VBSP":
        raise ValueError("不是 VBSP 文件")
    return [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]


def pak_bytes(raw: bytes) -> bytes:
    """取 PAKFILE 的原始字节。"""
    off, ln, _ver, _unc = read_header(raw)[LUMP_PAK]
    if ln <= 0:
        raise ValueError("目标 BSP 的 PAKFILE 为空")
    return raw[off:off + ln]


def extract_dct(raw: bytes) -> bytes:
    """从带字典 BSP 的 PAKFILE 里取出 stringtable_dictionary.dct。"""
    z = zipfile.ZipFile(io.BytesIO(pak_bytes(raw)))
    if DCT_NAME not in z.namelist():
        raise ValueError("源 BSP 的 PAKFILE 里没有 " + DCT_NAME)
    return z.read(DCT_NAME)


def rebuild_pak_with_dct(pak: bytes, dct: bytes) -> bytes:
    """把原 PAK 的全部条目重打一遍，并在末尾追加字典。"""
    old = zipfile.ZipFile(io.BytesIO(pak))
    items = [(n, old.read(n)) for n in old.namelist() if n != DCT_NAME]
    new_io = io.BytesIO()
    with zipfile.ZipFile(new_io, "w", zipfile.ZIP_STORED) as z:
        for name, data in items:
            z.writestr(name, data)
        z.writestr(DCT_NAME, dct)
    return new_io.getvalue()


def sha256(b: bytes) -> str:
    """字节流的 SHA256。"""
    return hashlib.sha256(b).hexdigest().upper()


def main() -> int:
    """主流程：取字典 → 重打 PAK → 追加到文件尾 → 只改 lump40 → 自检。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--dict-bsp", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audit", default="")
    args = ap.parse_args()

    src = Path(args.dict_bsp)
    tgt = Path(args.target)
    out = Path(args.out)
    map_name = tgt.stem

    raw_src = src.read_bytes()
    raw_tgt = tgt.read_bytes()
    dct = extract_dct(raw_src)

    # —— 防串图：字典里必须引用目标地图的 bsp 路径 ——
    bsp_refs = len(re.findall(("maps/" + map_name + r"\.bsp").encode(), dct))
    if bsp_refs == 0:
        raise SystemExit(f"字典里找不到 maps/{map_name}.bsp，拒绝跨图注入（可能拿错源 BSP）")

    entries_before = zipfile.ZipFile(io.BytesIO(pak_bytes(raw_tgt))).namelist()
    if DCT_NAME in entries_before:
        raise SystemExit("目标 BSP 的 PAKFILE 已含字典，无需注入")

    new_pak = rebuild_pak_with_dct(pak_bytes(raw_tgt), dct)

    # —— 追加到文件末尾，只重指向 lump40 ——
    buf = bytearray(raw_tgt)
    new_off = len(buf)
    buf.extend(new_pak)
    struct.pack_into("<iiii", buf, 12 + LUMP_PAK * 16, new_off, len(new_pak), 0, 0)

    # —— 自检 1：其余 lump 的字节必须完全没变 ——
    old_hdr = read_header(raw_tgt)
    new_hdr = read_header(bytes(buf))
    changed = []
    for i in range(64):
        if i == LUMP_PAK:
            continue
        o_off, o_len = old_hdr[i][0], old_hdr[i][1]
        n_off, n_len = new_hdr[i][0], new_hdr[i][1]
        if o_off != n_off or o_len != n_len or raw_tgt[o_off:o_off + o_len] != bytes(buf)[n_off:n_off + n_len]:
            changed.append(i)
    if changed:
        raise SystemExit(f"非 PAKFILE lump 被改动，拒绝写出：{changed}")

    # —— 自检 2：新 PAK 能正常打开、字典在、原有条目一条不少 ——
    z2 = zipfile.ZipFile(io.BytesIO(bytes(buf)[new_hdr[LUMP_PAK][0]:new_hdr[LUMP_PAK][0] + new_hdr[LUMP_PAK][1]]))
    names2 = z2.namelist()
    missing = [n for n in entries_before if n not in names2]
    if missing or DCT_NAME not in names2:
        raise SystemExit(f"新 PAK 校验失败：missing={missing}")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(buf))

    # —— 自检 3：整体字节流里能搜到字典目录串（与 r514 的判据一致）——
    dict_in_bsp = b"stringtable_dictionary" in bytes(buf)
    rec = {
        "map": map_name,
        "dict_bsp": str(src),
        "target": str(tgt),
        "out": str(out),
        "old_bytes": len(raw_tgt),
        "new_bytes": len(buf),
        "delta": len(buf) - len(raw_tgt),
        "dct_bytes": len(dct),
        "dct_sha256": sha256(dct),
        "pak_old_bytes": old_hdr[LUMP_PAK][1],
        "pak_new_bytes": len(new_pak),
        "pak_entries_before": entries_before,
        "pak_entries_after": names2,
        "dct_bsp_path_refs": bsp_refs,
        "changed_lumps": [LUMP_PAK],
        "dict_in_bsp_scan": dict_in_bsp,
        "out_sha256": sha256(bytes(buf)),
    }
    if args.audit:
        Path(args.audit).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DICT_INJECT_OK=1 old_bytes={rec['old_bytes']} new_bytes={rec['new_bytes']} "
          f"dct_bytes={rec['dct_bytes']} changed_lumps=40 dict_in_bsp={dict_in_bsp}")
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    return 0 if dict_in_bsp else 5


if __name__ == "__main__":
    raise SystemExit(main())
