# -*- coding: utf-8 -*-
"""去掉麦田三图 trigger_changelevel 上多余的 OnStartTouch Command 输出。

保留 trigger_changelevel 本体和 map/landmark，让引擎按玩家触碰正常换关；
只删除会因“开局已有实体在触发体内”而误触发的 Command 输出。
BSP 和 VMF 同步，避免重编回退。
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


def blocks(text: str):
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(text[start:i + 1])
                start = None
    return out


def clean_text(text: str) -> tuple[str, int]:
    kept = []
    removed = 0
    for block in blocks(text):
        if '"classname" "trigger_changelevel"' in block:
            lines = [ln for ln in block.splitlines() if '"OnStartTouch"' not in ln]
            removed += len(block.splitlines()) - len(lines)
            kept.append("\n".join(lines))
        else:
            kept.append(block)
    return "\n".join(kept) + "\n", removed


def write_bsp(path: Path, text: str) -> None:
    raw = path.read_bytes()
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    # 实体段在文件末尾时先截掉旧段，避免反复追加膨胀
    if off + length == len(raw):
        raw = raw[:off]
    out = bytearray(raw)
    data = (text + "\x00").encode("utf-8")
    new_off = len(out)
    out.extend(data)
    struct.pack_into("<iiii", out, 12, new_off, len(data), ver, four)
    path.write_bytes(out)


def strip_vmf(path: Path) -> int:
    from srctools.vmf import VMF

    vmf = VMF.parse(path)
    removed = 0
    for ent in vmf.entities:
        if ent["classname"] != "trigger_changelevel":
            continue
        keep = []
        for out in ent.outputs:
            if out.output == "OnStartTouch" and "changelevel" in out.params:
                removed += 1
            else:
                keep.append(out)
        ent.outputs = keep
    text = vmf.export(inc_version=False)
    path.write_text(text, encoding="utf-8")
    return removed


def main() -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in NAMES:
        bsp = MAPS / f"{name}.bsp"
        vmf = MAPS / f"{name}.vmf"
        shutil.copy2(bsp, bsp.with_suffix(f".bsp.bak-r52-noout-{stamp}"))
        shutil.copy2(vmf, vmf.with_suffix(f".vmf.bak-r52-noout-{stamp}"))
        raw = bsp.read_bytes()
        off, length, _, _ = struct.unpack_from("<iiii", raw, 12)
        text = raw[off:off + length].rstrip(b"\x00").decode("utf-8", "ignore")
        new_text, n_bsp = clean_text(text)
        write_bsp(bsp, new_text)
        n_vmf = strip_vmf(vmf)
        print(f"{name}: BSP 删 {n_bsp} 行，VMF 删 {n_vmf} 行，{bsp.stat().st_size} B")


if __name__ == "__main__":
    main()
