# -*- coding: utf-8 -*-
"""R121：修复 maze_alone 两个缺 classname 的细节实体，并平移 GAME_LUMP 偏移。

这两个实体在 VMF 里是 prop_dynamic_override，但 BSP entity lump 里 classname
被漏掉，引擎在实体解析阶段直接弹 `classname missing from entity!` 致命错误。
只给两个块补回 classname；随后按 BSP 新布局平移 GAME_LUMP 内部 file_off。
"""
from __future__ import annotations

import json
import re
import shutil
import struct
import sys
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import read_blobs, patch_one_raw_lump, sha_bytes, sha_path  # noqa: E402
from r116_island_c1_planter_fix_v2 import shift_game_lump_offsets  # noqa: E402

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r121_maze_dct_backup_20261128-151938"
SRC = ROOT / "maps" / "maze_alone.bsp"
OUT = ROOT / "maps" / "maze_alone_fixed_entity.bsp"
AUDIT = ROOT / "reports" / "r121_maze_alone_entity_fix_audit.json"
TARGETS = ("maze_detail_r39_pallet", "maze_detail_r39_trash")


def offset_of(raw: bytes, idx: int) -> int:
    """从 BSP 头取 lump 绝对偏移。"""
    return struct.unpack_from("<i", raw, 8 + idx * 16 + 4)[0]


def add_classname(text: str, target: str) -> tuple[str, int]:
    """在目标实体块 `{` 后插入 classname，返回新文本和替换数。"""
    pat = re.compile(r"\{\n(?=(?:[^{}]*?)\"targetname\" \"" + re.escape(target) + r"\")")
    return pat.subn('{\n"classname" "prop_dynamic_override"\n', text)


def main() -> int:
    """执行修复与审计。"""
    if not SRC.exists() or not BACKUP.exists():
        raise SystemExit("缺少 maze_alone 源或备份")
    if sha_path(SRC) != sha_path(BACKUP / "maze_alone.bsp"):
        raise SystemExit("maze_alone 源与备份不一致")

    raw, blobs, rev = read_blobs(SRC)
    ent = blobs[BSP_LUMPS.ENTITIES.value].decode("utf-8")
    counts = {}
    for t in TARGETS:
        ent, n = add_classname(ent, t)
        counts[t] = n
    if any(n != 1 for n in counts.values()):
        raise RuntimeError(f"classname 插入次数异常: {counts}")
    new_ent = ent.encode("utf-8")
    if new_ent == blobs[BSP_LUMPS.ENTITIES.value]:
        raise RuntimeError("entity lump 未变化")

    patch_one_raw_lump(SRC, new_ent, BSP_LUMPS.ENTITIES.value, OUT)
    mid_raw, mid_blobs, mid_rev = read_blobs(OUT)
    old_g = offset_of(raw, BSP_LUMPS.GAME_LUMP.value)
    mid_g = offset_of(mid_raw, BSP_LUMPS.GAME_LUMP.value)
    delta = mid_g - old_g
    if delta == 0:
        raise RuntimeError("entity 增长后 GAME_LUMP 未移动，状态异常")
    shifted = shift_game_lump_offsets(mid_blobs[BSP_LUMPS.GAME_LUMP.value], delta)
    patch_one_raw_lump(OUT, shifted, BSP_LUMPS.GAME_LUMP.value, OUT)

    final_raw, final_blobs, final_rev = read_blobs(OUT)
    other = [
        i for i in range(64)
        if i not in (BSP_LUMPS.ENTITIES.value, BSP_LUMPS.GAME_LUMP.value)
        and final_blobs[i] != blobs[i]
    ]
    if other or final_rev != rev:
        raise RuntimeError(f"非目标 lump/revision 被改动: {other}")

    bsp = BSP(str(OUT))
    bad = [(i, repr(e.get("classname"))) for i, e in enumerate(bsp.ents.entities) if not e.get("classname")]
    targets = {t: [] for t in TARGETS}
    for e in bsp.ents.entities:
        if e.get("targetname") in targets:
            targets[e["targetname"]].append(e.get("classname"))
    if bad or any(v != ["prop_dynamic_override"] for v in targets.values()):
        raise RuntimeError(f"实体修复失败: bad={bad} targets={targets}")

    shutil.copy2(OUT, GAME / "maps" / "maze_alone.bsp")

    audit = {
        "round": "R121",
        "map": "maze_alone",
        "change": "add missing classname prop_dynamic_override to two detail entities; shift GAME_LUMP file_off",
        "targets": targets,
        "entity_count": len(bsp.ents.entities),
        "bad_classname_count": len(bad),
        "game_lump": {
            "original_offset": old_g,
            "new_offset": mid_g,
            "delta_bytes": delta,
            "old_bytes": len(mid_blobs[BSP_LUMPS.GAME_LUMP.value]),
            "new_bytes": len(shifted),
            "old_sha256": sha_bytes(mid_blobs[BSP_LUMPS.GAME_LUMP.value]),
            "new_sha256": sha_bytes(shifted),
        },
        "bsp": {
            "original_bytes": len(raw),
            "new_bytes": len(final_raw),
            "original_sha256": sha_path(SRC),
            "new_sha256": sha_path(OUT),
            "other_lump_diffs": other,
            "map_revision_preserved": final_rev == rev,
        },
        "game_loose_sha256": sha_path(GAME / "maps" / "maze_alone.bsp"),
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
