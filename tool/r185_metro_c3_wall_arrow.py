"""R185：给 metro_c3 默认机位正前方的空白瓷砖墙追加一个橙色疏散箭头贴花。

设计约束：
- 只追加 infodecal 实体，不改 brush、PVS、NAV、光照，不引入新模型；
- 贴花复用该图已有 9 次的 decals/checkpointarrow01_orange，避免 precache 风险；
- 墙面在 x=-978.4，贴花原点放在 x=-977.6（墙面前方 0.8 单位），不埋墙、不悬空；
- 高度 z=-700，约在玩家视线高度；y=-2019 正对默认出生点。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"

BLOCK = '''
{
"classname" "infodecal"
"targetname" "r185_metro_c3_wall_arrow"
"texture" "decals/checkpointarrow01_orange"
"origin" "-977.60 -2019.20 -700.00"
"angles" "0 0 0"
}
'''


def append_entity_lump(src: Path, dst: Path, block: str) -> tuple[int, int]:
    """把新 ENTITIES lump 追加到 BSP 文件尾，并改写目录项指向它。

    这张图的 ENTITIES 夹在其它 lump 中间，不能原地扩容。做法是保留旧块原位、
    在文件尾写一份完整的新实体块，只把 lump 目录的 offset/length 指向新块；
    其它 lump 的偏移完全不变，不会破坏几何、PVS、光照或 NAV。
    """
    raw = bytearray(src.read_bytes())
    # Source BSP 头 12 字节，lump 0 目录项就在 12：offset/length/version/four。
    off, length, ver, four = struct.unpack_from("<iiii", raw, 12)
    old = bytes(raw[off:off + length]).decode("utf8", "ignore").rstrip("\x00")
    if not old.endswith("\n"):
        old += "\n"
    new_text = old + block.strip() + "\n"
    data = (new_text + "\x00").encode("utf8")
    new_off = len(raw)
    raw.extend(data)
    struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
    dst.write_bytes(raw)
    return length, len(data)


def add_vmf_entity(path: Path) -> tuple[int, int]:
    """同步写回 VMF，保证以后重新编译不会丢这个贴花。"""
    from srctools.vmf import Entity, VMF

    vmf = VMF.parse(path)
    before = len(vmf.entities)
    ent = Entity(vmf, {
        "classname": "infodecal",
        "targetname": "r185_metro_c3_wall_arrow",
        "texture": "decals/checkpointarrow01_orange",
        "origin": "-977.60 -2019.20 -700.00",
        "angles": "0 0 0",
    })
    vmf.entities.append(ent)
    with path.open("w", encoding="utf8", newline="\n") as f:
        vmf.export(f)
    return before, len(vmf.entities)


if __name__ == "__main__":
    # BSP 已写入时允许只补 VMF，避免重复追加实体。
    raw = BSP.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    ent_text = raw[off:off + length].decode("utf8", "ignore")
    if "r185_metro_c3_wall_arrow" in ent_text:
        print("BSP_SKIP already contains r185_metro_c3_wall_arrow")
    else:
        old_len, new_len = append_entity_lump(BSP, BSP, BLOCK)
        print(f"BSP_ENT_LUMP {old_len} -> {new_len} bytes")
    before, after = add_vmf_entity(VMF)
    print(f"VMF_ENTITIES {before} -> {after}")
    print(f"BSP_SIZE {BSP.stat().st_size}")
    print(f"VMF_SIZE {VMF.stat().st_size}")
