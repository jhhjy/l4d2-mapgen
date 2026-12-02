# -*- coding: utf-8 -*-
"""第四批补充修正：把 c2 托盘的实体类改成 prop_dynamic_override。

wood_pallet001a 作为 prop_dynamic 时在当前地图不显示，和迷宫纸箱同类问题。
只改 classname，BSP 用追加完整 ENTITIES 的旧方法，PVS/几何/碰撞不变。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from install_all_details import rebuild_bsp, parse_lumps  # noqa: E402

MAP = "island_c2"
TARGET = "i2_detail_pallet"
VMF = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
BSP = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
OUT = ROOT / "reports" / "all_maps_detail_round4_classfix_20261122.json"


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest().upper()


def replace_class(text: str, target: str, old: str, new: str) -> tuple[str, bool]:
    """在 targetname 对应实体块内替换 classname，避免动到其他实体。"""
    marker = f'"targetname" "{target}"'
    pos = text.find(marker)
    if pos < 0:
        raise RuntimeError(f"找不到 {target}")
    # VMF 的实体块前面有 entity 关键字，BSP 的 ENTITIES lump 里没有；
    # 统一从 targetname 前最近的 { 开始，只改块内内容，不动外层关键字。
    start = text.rfind("{", 0, pos)
    if start < 0:
        raise RuntimeError(f"{target} 找不到实体块起点")
    end = text.find("}", pos)
    if end < 0:
        raise RuntimeError(f"{target} 找不到实体块终点")
    block = text[start:end + 1]
    old_line = f'"classname" "{old}"'
    if old_line not in block:
        raise RuntimeError(f"{target} 里找不到 {old_line}")
    return text[:start] + block.replace(old_line, f'"classname" "{new}"', 1) + text[end + 1:], True


def main() -> int:
    vmf = VMF.read_text(encoding="utf-8")
    data = BSP.read_bytes()
    lumps = parse_lumps(data)[1]
    ent_off, ent_len, _, _ = lumps[0]
    ent = data[ent_off:ent_off + ent_len].decode("latin-1").rstrip("\x00")
    before_size = len(data)
    before_sha = sha1(data)
    pvs_off, pvs_len = lumps[4][0], lumps[4][1]
    before_pvs = sha1(data[pvs_off:pvs_off + pvs_len])

    vmf_new, ok1 = replace_class(vmf, TARGET, "prop_dynamic", "prop_dynamic_override")
    ent_new, ok2 = replace_class(ent, TARGET, "prop_dynamic", "prop_dynamic_override")
    if not (ok1 and ok2):
        raise RuntimeError("VMF/BSP 类名未替换")

    new_ent = (ent_new.rstrip() + "\x00").encode("latin-1")
    bsp_new, meta = rebuild_bsp(data, new_ent)
    after_pvs = sha1(bsp_new[pvs_off:pvs_off + pvs_len])

    VMF.write_text(vmf_new, encoding="utf-8")
    BSP.write_bytes(bsp_new)
    out = {
        "map": MAP,
        "target": TARGET,
        "old_class": "prop_dynamic",
        "new_class": "prop_dynamic_override",
        "bsp_size_before": before_size,
        "bsp_size_after": len(bsp_new),
        "bsp_sha1_before": before_sha,
        "bsp_sha1_after": sha1(bsp_new),
        "pvs_sha1_before": before_pvs,
        "pvs_sha1_after": after_pvs,
        "pvs_same": before_pvs == after_pvs,
        "meta": meta,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
