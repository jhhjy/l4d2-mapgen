# -*- coding: utf-8 -*-
"""R176：把 metro_c1 垃圾桶的 solid 从 0 改成 6，赋予实体碰撞。

只改目标实体里的 `"solid" "0"`，不改 ENT 长度、不移动任何 lump。
VMF 同步改同一 targetname 的实体，保证后续重编译不丢碰撞。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "metro_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "metro_c1.vmf"
OUT = ROOT / "reports" / "r176_metro_c1_solid6_inject.json"
TARGET = b'"targetname" "r175_metro_c1_trashcan"'
OLD = b'"solid" "0"'
NEW = b'"solid" "6"'


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def replace_once(raw: bytes, path: Path) -> bytes:
    """在目标实体块内替换 solid；要求长度不变，避免偏移变化。"""
    start = raw.find(TARGET)
    if start < 0:
        raise SystemExit(f"{path.name}: 找不到目标实体")
    end = raw.find(b"}", start)
    pos = raw.find(OLD, start, end)
    if pos < 0:
        raise SystemExit(f"{path.name}: 目标实体里找不到 solid 0")
    if raw.find(OLD, pos + len(OLD), end) >= 0:
        raise SystemExit(f"{path.name}: 目标实体里 solid 0 不唯一")
    if len(OLD) != len(NEW):
        raise SystemExit("solid 值长度不一致，拒绝改偏移")
    return raw[:pos] + NEW + raw[pos + len(OLD):]


def main() -> None:
    """改 BSP 与 VMF，并输出结果。"""
    bsp_before = BSP_PATH.read_bytes()
    vmf_before = VMF_PATH.read_bytes()
    bsp_after = replace_once(bsp_before, BSP_PATH)
    vmf_after = replace_once(vmf_before, VMF_PATH)
    if len(bsp_after) != len(bsp_before) or len(vmf_after) != len(vmf_before):
        raise SystemExit("替换后文件长度变化，拒绝写入")
    BSP_PATH.write_bytes(bsp_after)
    VMF_PATH.write_bytes(vmf_after)
    result = {
        "round": "R176",
        "map": "metro_c1",
        "target": "r175_metro_c1_trashcan",
        "change": "solid 0 → 6",
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "shrink_same": len(bsp_after) == len(bsp_before),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
