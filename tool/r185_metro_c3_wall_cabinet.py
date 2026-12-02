"""R185：把 metro_c3 默认机位墙脚补一个已 precache 的小型维护柜。

背景：橙色疏散箭头 infodecal 在垂直墙上用 0° 看不见，用 90° 连续两次启动
早退；不拿不稳定实体交付。改为复用该图已经出现过的
models/props_buildables/small_cabinet.mdl，落地摆在西墙脚下：
- 不引入新模型，规避 precache 崩溃；
- z=-767 与地面齐平，不悬空；
- solid=0 只做视觉，不改碰撞，不堵出生点；
- 只追加一个 prop_dynamic，不改 brush/PVS/NAV/光照。
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"

BLOCK = '''
{
"classname" "prop_dynamic"
"targetname" "r185_metro_c3_wall_cabinet"
"model" "models/props_buildables/small_cabinet.mdl"
"origin" "-930.00 -2040.00 -767.00"
"angles" "0 0 0"
"solid" "0"
"spawnflags" "0"
"rendermode" "0"
}
'''


def entity_blocks(text: str) -> list[str]:
    """按花括号深度切出顶层实体块。"""
    out, depth, start = [], 0, None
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


def rewrite_bsp() -> tuple[int, int]:
    """移除旧箭头块，追加维护柜块；整块重写到文件尾，避免原地长度错位。"""
    raw = bytearray(BSP.read_bytes())
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    text = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    blocks = [b for b in entity_blocks(text) if "r185_metro_c3_wall_arrow" not in b]
    if len(blocks) == len(entity_blocks(text)):
        raise RuntimeError("BSP 里没找到旧箭头块，拒绝重复追加")
    blocks.append(BLOCK.strip())
    data = ("\n".join(blocks) + "\n\x00").encode("utf8")
    raw = raw[:off]
    new_off = len(raw)
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    BSP.write_bytes(raw)
    return length, len(data)


def rewrite_vmf() -> tuple[int, int]:
    """同步删掉旧箭头、写入维护柜，保证以后重新编译一致。"""
    from srctools.vmf import Entity, VMF as VMFClass

    vmf = VMFClass.parse(VMF)
    before = len(vmf.entities)
    vmf.entities = [e for e in vmf.entities if e.get("targetname", "") != "r185_metro_c3_wall_arrow"]
    ent = Entity(vmf, {
        "classname": "prop_dynamic",
        "targetname": "r185_metro_c3_wall_cabinet",
        "model": "models/props_buildables/small_cabinet.mdl",
        "origin": "-930.00 -2040.00 -767.00",
        "angles": "0 0 0",
        "solid": "0",
        "spawnflags": "0",
        "rendermode": "0",
    })
    vmf.entities.append(ent)
    with VMF.open("w", encoding="utf8", newline="\n") as f:
        vmf.export(f)
    return before, len(vmf.entities)


if __name__ == "__main__":
    raw = BSP.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    ent_text = raw[off:off + length].decode("utf8", "ignore")
    if "r185_metro_c3_wall_cabinet" in ent_text:
        print("BSP_SKIP already contains r185_metro_c3_wall_cabinet")
    else:
        old_len, new_len = rewrite_bsp()
        print(f"BSP_ENT_LUMP {old_len} -> {new_len} bytes")
    before, after = rewrite_vmf()
    print(f"VMF_ENTITIES {before} -> {after}")
    print(f"BSP_SIZE {BSP.stat().st_size}")
    print(f"VMF_SIZE {VMF.stat().st_size}")
