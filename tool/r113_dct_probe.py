# -*- coding: utf-8 -*-
"""R113：只读审计 BSP 内 stringtable_dictionary.dct 的结构与哈希。

本脚本不写任何 BSP/VPK，仅从 PAKFILE 中读出 .dct，打印：
大小、SHA256、头 64 字节、可打印 ASCII/UTF-16 片段、空字节分段数量。
用于判断跨图词典是否同源，避免把不匹配词典硬塞进 island_c3。
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS


DCT_NAME = "stringtable_dictionary.dct"


def read_dct_from_bsp(path: Path) -> bytes | None:
    """从 BSP 的 PAKFILE 中读取 .dct；没有则返回 None。"""
    bsp = BSP(str(path))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        names = z.namelist()
        if DCT_NAME not in names:
            return None
        return z.read(DCT_NAME)


def printable_preview(data: bytes, width: int = 64) -> str:
    """把二进制头转成可打印 ASCII 预览，非打印字符用点代替。"""
    return "".join(chr(b) if 32 <= b < 127 else "." for b in data[:width])


def utf16_preview(data: bytes, width: int = 128) -> str:
    """尝试按 UTF-16LE 抽取可打印片段，用于识别文本词典。"""
    try:
        text = data[:width].decode("utf-16le", errors="ignore")
    except Exception:
        return ""
    return re.sub(r"[^0-9A-Za-z_./\\ -]", "", text)


def inspect(name: str, data: bytes) -> dict:
    """返回单个 .dct 的结构摘要。"""
    # 空字节分段可以粗判是 C 字符串表还是长度前缀表
    segments = [s for s in data.split(b"\x00") if len(s) >= 2]
    ascii_runs = re.findall(rb"[ -~]{4,}", data)
    utf16_runs = re.findall(rb"(?:[ -~]\x00){4,}", data)
    return {
        "name": name,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest().upper(),
        "head_hex": data[:32].hex().upper(),
        "head_ascii": printable_preview(data),
        "head_utf16": utf16_preview(data),
        "nul_segments": len(segments),
        "ascii_runs": len(ascii_runs),
        "utf16_runs": len(utf16_runs),
        "sample_ascii": [r.decode("ascii", errors="replace")[:80] for r in ascii_runs[:8]],
        "sample_utf16": [r.decode("utf-16le", errors="replace")[:80] for r in utf16_runs[:8]],
    }


def main() -> int:
    """命令行入口：传入 BSP 或 .dct 路径，输出 JSON。"""
    inputs = [Path(p) for p in sys.argv[1:]]
    results = []
    for path in inputs:
        if not path.exists():
            results.append({"name": str(path), "error": "missing"})
            continue
        if path.suffix.lower() == ".dct":
            data = path.read_bytes()
            results.append(inspect(str(path), data))
        elif path.suffix.lower() == ".bsp":
            data = read_dct_from_bsp(path)
            if data is None:
                results.append({"name": str(path), "error": "no_dct"})
            else:
                results.append(inspect(str(path), data))
        else:
            results.append({"name": str(path), "error": "unsupported"})
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
