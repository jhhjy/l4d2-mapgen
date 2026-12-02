# -*- coding: utf-8 -*-
"""第52轮：把麦田三张图的自动曝光收低，作为夜景收口。

只改逻辑自动输出的 tonemap 参数，不重烘 lightmap：
- SetAutoExposureMin 1.0 -> 0.55
- SetAutoExposureMax 2.5 -> 1.15
BSP entity lump 和 VMF 的 logic_auto 都同步，避免以后重编丢参数。
"""
from __future__ import annotations

import re
import shutil
import struct
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPS = ROOT / "maps" / "campaign"
NAMES = ["wheat_c1", "wheat_c2", "wheat_c3"]
MIN_EXPOSURE = "0.55"
MAX_EXPOSURE = "1.15"


def edit_ent(text: str) -> str:
    for key, value in [
        ("SetAutoExposureMin", MIN_EXPOSURE),
        ("SetAutoExposureMax", MAX_EXPOSURE),
    ]:
        text, n = re.subn(rf"({key},)[^,\"]+", rf"\g<1>{value}", text)
        if n != 1:
            raise RuntimeError(f"{key} 出现 {n} 次，预期 1 次")
    return text


def write_bsp(path: Path, text: str) -> None:
    raw = path.read_bytes()
    off, length, version, fourcc = struct.unpack_from("<iiii", raw, 12)
    clean = (text + "\n").encode("utf-8") + b"\x00"
    out = bytearray(raw)
    out.extend(clean)
    struct.pack_into("<iiii", out, 12, len(raw), len(clean), version, fourcc)
    path.write_bytes(bytes(out))


def edit_vmf(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    for key, value in [
        ("SetAutoExposureMin", MIN_EXPOSURE),
        ("SetAutoExposureMax", MAX_EXPOSURE),
    ]:
        text, n = re.subn(rf"({key},)[^,\"]+", rf"\g<1>{value}", text)
        if n != 1:
            raise RuntimeError(f"{path.name}: {key} 出现 {n} 次")
    path.write_text(text, encoding="utf-8")


def main() -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in NAMES:
        bsp = MAPS / f"{name}.bsp"
        vmf = MAPS / f"{name}.vmf"
        shutil.copy2(bsp, bsp.with_suffix(f".bsp.bak-r52-night-{stamp}"))
        shutil.copy2(vmf, vmf.with_suffix(f".vmf.bak-r52-night-{stamp}"))
        raw = bsp.read_bytes()
        off, length, _, _ = struct.unpack_from("<iiii", raw, 12)
        text = raw[off:off + length].rstrip(b"\x00").decode("utf-8", "ignore")
        write_bsp(bsp, edit_ent(text))
        edit_vmf(vmf)
        print(f"{name}: BSP/VMF 曝光已改，{bsp.stat().st_size} B")


if __name__ == "__main__":
    main()
