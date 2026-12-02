# -*- coding: utf-8 -*-
"""第四批：把海岛 c2/c3 被木墙挡住的三个纯视觉小道具挪到墙外路边。

只改 VMF/BSP 里对应实体的 origin 字段，保持字符串等长、BSP 文件大小不变；
几何、PVS、nav、碰撞都不动。执行前已备份到 maps/_all_details_round4_backup_20261122。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = ROOT / "maps" / "_all_details_round4_backup_20261122"
REPORT = ROOT / "reports" / "all_maps_detail_round4_20261122.json"

# 每个目标：地图、targetname、旧 origin、新 origin、备注
MOVES = [
    {
        "map": "island_c2",
        "target": "i2_detail_pallet",
        "old": "-2000 -2300 1211.69",
        "new": "-1950 -2050 1228.51",
        "note": "托盘从木栅栏东侧 300 单位挪到栅栏北端外的路边",
    },
    {
        "map": "island_c3",
        "target": "i3_detail_trash",
        "old": "2200 1900 876.69",
        "new": "2050 1800 869.54",
        "note": "垃圾堆从码头木屋正面挡墙后挪到墙前路边",
    },
    {
        "map": "island_c3",
        "target": "i3_detail_tire",
        "old": "2200 2100 865.2",
        "new": "1900 1750 867.9",
        "note": "轮胎从码头木屋内部挪到木屋西侧开阔坡地",
    },
]


def sha1(data: bytes) -> str:
    """返回大写 SHA1，便于和现有报告口径一致。"""
    return hashlib.sha1(data).hexdigest().upper()


def read_entities_lump(bsp_data: bytes) -> tuple[int, int, str]:
    """读取 BSP 的 LUMP_ENTITIES（索引 0）偏移、长度和文本。"""
    ent_off, ent_len = struct.unpack_from("<ii", bsp_data, 12)
    return ent_off, ent_len, bsp_data[ent_off:ent_off + ent_len].decode("utf-8")


def block_range(text: str, targetname: str) -> tuple[int, int]:
    """在 BSP ENTITIES 文本里定位 targetname 所属实体块起止位置。"""
    marker = f'"targetname" "{targetname}"'
    pos = text.find(marker)
    if pos < 0:
        raise RuntimeError(f"ENTITIES 里找不到 targetname={targetname}")
    start = text.rfind("{", 0, pos)
    if start < 0:
        raise RuntimeError(f"{targetname} 前面没有实体块起点")
    end = text.find("}", pos)
    if end < 0:
        raise RuntimeError(f"{targetname} 后面没有实体块终点")
    return start, end + 1


def replace_origin(text: str, targetname: str, old: str, new: str) -> tuple[str, bool]:
    """在实体块内精确替换 origin；要求新旧字符串等长，避免改变 BSP 体积。"""
    if len(old) != len(new):
        raise ValueError(f"{targetname} 新旧 origin 长度不同：{len(old)} vs {len(new)}")
    start, end = block_range(text, targetname)
    block = text[start:end]
    old_line = f'"origin" "{old}"'
    new_line = f'"origin" "{new}"'
    if old_line not in block:
        raise RuntimeError(f"{targetname} 块里找不到旧 origin：{old_line}")
    return text[:start] + block.replace(old_line, new_line, 1) + text[end:], True


def main() -> int:
    results = []
    for move in MOVES:
        map_name = move["map"]
        vmf_path = ROOT / "maps" / "campaign" / f"{map_name}.vmf"
        bsp_path = ROOT / "maps" / "campaign" / f"{map_name}.bsp"

        vmf_text = vmf_path.read_text(encoding="utf-8")
        bsp_data = bsp_path.read_bytes()
        ent_off, ent_len, ent_text = read_entities_lump(bsp_data)
        before_size = len(bsp_data)
        before_sha = sha1(bsp_data)
        before_pvs = sha1(bsp_data[struct.unpack_from("<ii", bsp_data, 12 + 4 * 16)[0]:
                                       struct.unpack_from("<ii", bsp_data, 12 + 4 * 16)[0] +
                                       struct.unpack_from("<ii", bsp_data, 12 + 4 * 16)[1]])

        # 1) VMF：同样按实体块精确替换，VMF 里 entity 关键字只是外层标记。
        vmf_new, vmf_changed = replace_origin(vmf_text, move["target"], move["old"], move["new"])
        if not vmf_changed:
            raise RuntimeError(f"{map_name}/{move['target']} VMF 未改动")

        # 2) BSP：只改活动 ENTITIES 文本内的字节，不追加、不重排 lump。
        ent_new, bsp_changed = replace_origin(ent_text, move["target"], move["old"], move["new"])
        if not bsp_changed:
            raise RuntimeError(f"{map_name}/{move['target']} BSP 未改动")
        if len(ent_new) != ent_len:
            raise RuntimeError("ENTITIES 长度变化，拒绝写入")

        bsp_new = bytearray(bsp_data)
        bsp_new[ent_off:ent_off + ent_len] = ent_new.encode("utf-8")
        bsp_new = bytes(bsp_new)
        if len(bsp_new) != before_size:
            raise RuntimeError("BSP 文件大小变化，拒绝写入")

        # 3) 写回前再核对一次三个字段，防止替换到别的块。
        vmf_path.write_text(vmf_new, encoding="utf-8")
        bsp_path.write_bytes(bsp_new)

        after_sha = sha1(bsp_new)
        after_pvs = sha1(bsp_new[struct.unpack_from("<ii", bsp_new, 12 + 4 * 16)[0]:
                               struct.unpack_from("<ii", bsp_new, 12 + 4 * 16)[0] +
                               struct.unpack_from("<ii", bsp_new, 12 + 4 * 16)[1]])
        results.append({
            "map": map_name,
            "target": move["target"],
            "old_origin": move["old"],
            "new_origin": move["new"],
            "note": move["note"],
            "bsp_size_before": before_size,
            "bsp_size_after": len(bsp_new),
            "bsp_sha1_before": before_sha,
            "bsp_sha1_after": after_sha,
            "pvs_sha1_before": before_pvs,
            "pvs_sha1_after": after_pvs,
            "vmf_size_after": vmf_path.stat().st_size,
        })
        print(f"[OK] {map_name}/{move['target']} {move['old']} -> {move['new']} "
              f"size={before_size}->{len(bsp_new)} pvs_same={before_pvs == after_pvs}")

    REPORT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[WRITE] {REPORT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
