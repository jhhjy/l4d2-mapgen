# -*- coding: utf-8 -*-
"""直接改 maze_c2 的 ENTITIES lump，避免 srctools.save 丢掉压缩 BSP 的其他 lump。

maze_c2 原始 BSP 有 16.85 MB / PVS 786 KB；BSP.save 会把大量 lump 写空，导致地图不可用。
这里只替换 ENTITIES 字节，并用空格补齐到原长度，后续 lump 偏移全部不变。
"""
from __future__ import annotations

import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "campaign" / "maze_c2.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c2.vmf"
BACKUP = ROOT / "maps" / "r90_maze_consistency"


def bad(e) -> bool:
    return (
        (e["classname"] == "func_precipitation" and e.get("targetname") == "rain")
        or (e["classname"] == "ambient_generic" and e.get("targetname") == "r88_rain_loop")
        or (e["classname"] == "env_soundscape" and e.get("soundscape") == "Soundscape.MazeRain")
    )


def main() -> None:
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BSP_PATH, BACKUP / "maze_c2_before_entitypatch.bsp")
    shutil.copy2(VMF_PATH, BACKUP / "maze_c2_before_entitypatch.vmf")

    raw = BSP_PATH.read_bytes()
    ident, version = struct.unpack_from("<ii", raw, 0)
    count = 64
    lumps = []
    for i in range(count):
        off, length, lver, fourcc = struct.unpack_from("<iiii", raw, 8 + i * 16)
        lumps.append((off, length, lver, fourcc))
    ent_idx = BSP_LUMPS.ENTITIES.value
    ent_off, ent_len, ent_ver, ent_fourcc = lumps[ent_idx]
    old = raw[ent_off:ent_off + ent_len]

    bsp = BSP(str(BSP_PATH))
    before = len(bsp.ents.entities)
    removed = [e for e in bsp.ents.entities if bad(e)]
    bsp.ents.entities = [e for e in bsp.ents.entities if not bad(e)]
    new = BSP.write_ent_data(bsp.ents)
    if len(new) > ent_len:
        raise RuntimeError(f"新 ENTITIES 太长：{len(new)} > {ent_len}")

    # 末尾补空格到原长，保留最终 NUL；后续 lump 偏移不变
    if new.endswith(b"\x00"):
        payload = new[:-1] + b" " * (ent_len - len(new)) + b"\x00"
    else:
        payload = new + b" " * (ent_len - len(new))
    assert len(payload) == ent_len

    patched = raw[:ent_off] + payload + raw[ent_off + ent_len:]
    if len(patched) != len(raw):
        raise RuntimeError("整体长度变化")
    BSP_PATH.write_bytes(patched)
    shutil.copy2(BSP_PATH, GAME / "maps" / "maze_c2.bsp")

    # VMF 同步删实体，保持源文件与 BSP 一致
    vmf = VMF.parse(VMF_PATH)
    vmf_removed = [e for e in vmf.entities if bad(e)]
    vmf.entities = [e for e in vmf.entities if not bad(e)]
    VMF_PATH.write_text(vmf.export(inc_version=False), encoding="cp1251")

    # 回读：VISIBILITY 仍在，实体数下降，PVS 不丢
    check = BSP(str(BSP_PATH))
    vis = len(check.lumps[BSP_LUMPS.VISIBILITY].data)
    info = {
        "bytes": BSP_PATH.stat().st_size,
        "entities_before": before,
        "entities_after": len(check.ents.entities),
        "removed_bsp": len(removed),
        "removed_vmf": len(vmf_removed),
        "props": len(check.props),
        "pvs": vis,
        "ent_len": ent_len,
    }
    (ROOT / "reports" / "compile_test").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports" / "compile_test" / "r90_maze_c2_entitypatch.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(info, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
