# -*- coding: utf-8 -*-
"""R94c：maze_c2 的 118 个悬空杂草，直接修 sprp 记录。

maze_c2 的 BSP.save 会重写 LEAFS/ORIGINALFACES，不能整包保存。
这里走最窄的路径：
- 从 VBSP header -> GAME_LUMP -> prps 子块定位 sprp 数据；
- 只改 118 条 StaticProp 记录的前 3 个 float（origin）；
- 文件长度、LEAFS、原几何、光照、VIS、PAKFILE 全部保持不变；
- 同步 VMF 后重打 maze_campaign.vpk。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from datetime import datetime
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
CAMPAIGN = MAPS / "campaign"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
AUDIT = ROOT / "reports" / "r94_allmaps_ground_audit.json"
OUT = ROOT / "reports" / "r94c_maze_c2_groundfix.json"
NAME = "maze_c2"
VMF_PATH = CAMPAIGN / f"{NAME}.vmf"
BSP_PATH = CAMPAIGN / f"{NAME}.bsp"
GAME_PATH = GAME / "maps" / f"{NAME}.bsp"
KEY_LUMPS = ("LEAFS", "ORIGINALFACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "ENTITIES", "PAKFILE")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def find_game_lump(data: bytes, wanted: bytes) -> tuple[int, int]:
    """返回 GAME_LUMP 内某子块在整文件中的绝对偏移和长度。"""
    gl_idx = BSP_LUMPS.GAME_LUMP.value
    gl_off, gl_len, _, _ = struct.unpack_from("<iiii", data, 12 + gl_idx * 16)
    count = struct.unpack_from("<i", data, gl_off)[0]
    for j in range(count):
        eoff = gl_off + 4 + j * 16
        gid = data[eoff:eoff + 4]
        _flags, _ver, off, ln = struct.unpack_from("<HHii", data, eoff + 4)
        if gid == wanted:
            # Source 的 game lump 子块 offset 是整文件绝对偏移，不是相对 GAME_LUMP。
            return off, ln
    raise RuntimeError(f"GAME_LUMP 找不到 {wanted!r}")


def sprp_layout(sprp: bytes) -> tuple[int, int, int]:
    """返回 (记录起始偏移, 记录数, 单条记录字节数)。"""
    count_models = struct.unpack_from("<i", sprp, 0)[0]
    off = 4 + count_models * 128
    count_leafs = struct.unpack_from("<i", sprp, off)[0]
    off += 4 + count_leafs * 2  # STATICPROPLEAF = <H
    count_props = struct.unpack_from("<i", sprp, off)[0]
    off += 4
    record_size, remainder = divmod(len(sprp) - off, count_props)
    if remainder:
        raise RuntimeError(f"sprp 记录不能整除：{len(sprp) - off} / {count_props}")
    return off, count_props, record_size


def main() -> int:
    rows = json.loads(AUDIT.read_text(encoding="utf-8"))
    row = next(r for r in rows if r["map"] == NAME)
    selected = [
        x for x in row["selected"]
        if 25 <= x["drop"] <= 80 and not x.get("support_model")
    ]
    if len(selected) != 118:
        raise SystemExit(f"预期 118 条，实际 {len(selected)}")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = MAPS / f"r94c_maze_c2_groundfix_{stamp}"
    backup.mkdir(parents=True)
    for src in (VMF_PATH, BSP_PATH, GAME_PATH):
        shutil.copy2(src, backup / f"{NAME}_{src.name}")

    data = bytearray(BSP_PATH.read_bytes())
    before_sha = sha(bytes(data))
    sprp_abs, sprp_len = find_game_lump(data, b"prps")
    sprp = bytes(data[sprp_abs:sprp_abs + sprp_len])
    rec_start, rec_count, rec_size = sprp_layout(sprp)
    if rec_count != 243 or rec_size != 72:
        raise SystemExit(f"sprp 结构异常：{rec_count} 条 / {rec_size} 字节")
    print(f"SPRP abs={sprp_abs} len={sprp_len} rec_start={rec_start} rec_size={rec_size}")

    vmf = VMF.parse(VMF_PATH)
    static_ents = [e for e in vmf.entities if e["classname"] == "prop_static"]
    if len(static_ents) != 243:
        raise SystemExit(f"VMF prop_static 数量异常：{len(static_ents)}")

    applied = []
    for x in selected:
        i = x["index"]
        rec = rec_start + i * rec_size
        ox, oy, oz = struct.unpack_from("<fff", sprp, rec)
        if abs(ox - x["old"][0]) > 0.05 or abs(oy - x["old"][1]) > 0.05 or abs(oz - x["old"][2]) > 0.05:
            raise SystemExit(f"记录 {i} 原点不符：{ox},{oy},{oz} vs {x['old']}")
        struct.pack_into("<fff", data, sprp_abs + rec, ox, oy, x["new_z"])
        ent = static_ents[i]
        old = [float(v) for v in ent["origin"].split()[:3]]
        if abs(old[2] - x["old"][2]) > 0.05:
            raise SystemExit(f"VMF 实体 {i} 原点不符：{old} vs {x['old']}")
        ent["origin"] = f"{old[0]:.3f} {old[1]:.3f} {x['new_z']:.3f}"
        applied.append({"index": i, "old": old, "new_z": x["new_z"], "drop": x["drop"]})

    temp_vmf = backup / f"{NAME}_after.vmf"
    temp_bsp = backup / f"{NAME}_after.bsp"
    with temp_vmf.open("w", encoding="cp1251", newline="\n") as f:
        vmf.export(f, inc_version=False)
    temp_bsp.write_bytes(bytes(data))

    # 复验：文件大小不变、记录原点正确、关键 lump 不变。
    if temp_bsp.stat().st_size != BSP_PATH.stat().st_size:
        raise SystemExit("文件大小变化")
    before_bsp = BSP(str(BSP_PATH))
    before_keys = {name: sha(before_bsp.lumps[getattr(BSP_LUMPS, name)].data) for name in KEY_LUMPS}
    check_bsp = BSP(str(temp_bsp))
    after_keys = {name: sha(check_bsp.lumps[getattr(BSP_LUMPS, name)].data) for name in KEY_LUMPS}
    check = BSP(str(temp_bsp))
    if len(check.props) != 243:
        raise SystemExit("复验道具数异常")
    for item in applied:
        if abs(check.props[item["index"]].origin.z - item["new_z"]) > 0.05:
            raise SystemExit(f"复验目标 {item['index']} 未生效")
    changed = [name for name in KEY_LUMPS if before_keys[name] != after_keys[name]]
    if changed:
        raise SystemExit(f"关键 lump 变了：{changed}")
    sprp_after = check.get_game_lump(b"sprp")
    print("SPRP before/after sha", sha(sprp), sha(sprp_after))

    shutil.copy2(temp_vmf, VMF_PATH)
    shutil.copy2(temp_bsp, BSP_PATH)
    shutil.copy2(temp_bsp, GAME_PATH)

    result = {
        "round": "R94c",
        "map": NAME,
        "method": "raw sprp origin patch",
        "backup": str(backup),
        "changed": len(applied),
        "size_before": BSP_PATH.stat().st_size,
        "size_after": temp_bsp.stat().st_size,
        "sha256_before": before_sha,
        "sha256_after": sha(temp_bsp.read_bytes()),
        "game_sha256": sha(GAME_PATH.read_bytes()),
        "props": len(check.props),
        "ents": len(list(check.ents.entities)),
        "key_lumps_unchanged": True,
        "sprp_sha_before": sha(sprp),
        "sprp_sha_after": sha(sprp_after),
        "items": applied,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in result if k != "items"}, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
