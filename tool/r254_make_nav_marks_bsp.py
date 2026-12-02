# -*- coding: utf-8 -*-
"""R254：生成临时 BOT 探针 BSP/NAV，不改正式地图。

做法：从正式 maze_alone.bsp 复制一份，只在临时副本的 ENTITIES lump 追加
一个 logic_script 实体，指向 r254_nav_marks.nut；NAV 只同步 bsp_size 头。
测试结束后由 R254_bot_test.py 恢复游戏 maps 下的正式 BSP/NAV。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_BSP = ROOT / "maps" / "maze_alone.bsp"
SRC_NAV = ROOT / "maps" / "maze_alone.nav"
OUT_BSP = ROOT / "maps" / "_r254_nav_marks.bsp"
OUT_NAV = ROOT / "maps" / "_r254_nav_marks.nav"
OUT_JSON = ROOT / "reports" / "R254_probe_bsp.json"
SCRIPT_NAME = "r254_nav_marks"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    src_hash = sha(SRC_BSP)
    if OUT_BSP.exists():
        OUT_BSP.unlink()
    if OUT_NAV.exists():
        OUT_NAV.unlink()

    # 关键：只复制，不打开正式 BSP 写回；后续所有改动都落在 _r254_nav_marks.bsp。
    shutil.copy2(SRC_BSP, OUT_BSP)
    bsp = BSP(OUT_BSP)
    before = list(bsp.ents.entities)
    if any(e["classname"] == "logic_script" for e in before):
        raise RuntimeError("正式 BSP 已有 logic_script，拒绝重复注入")

    # srctools 的 add_ent 需要 Entity 对象，不能直接传 dict；
    # 只追加一个脚本实体，不动任何几何/实体键。
    from srctools import Entity
    probe_ent = Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "2142 2000 192",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    })
    bsp.ents.add_ent(probe_ent)
    bsp.save()

    # 重新读临时 BSP，确认脚本实体存在且唯一，且正式 BSP 哈希未变。
    check = BSP(OUT_BSP)
    ents = list(check.ents.entities)
    scripts = [e.get("vscripts") for e in ents if e["classname"] == "logic_script"]
    if scripts != [SCRIPT_NAME]:
        raise RuntimeError(f"脚本实体注入失败：{scripts}")
    if sha(SRC_BSP) != src_hash:
        raise RuntimeError("正式 BSP 被意外修改")

    # NAV v16 头：offset 12 是 bsp_size；只改这一处，保持导航数据原样。
    nav = bytearray(SRC_NAV.read_bytes())
    old_size = struct.unpack_from("<I", nav, 12)[0]
    struct.pack_into("<I", nav, 12, OUT_BSP.stat().st_size)
    OUT_NAV.write_bytes(nav)

    result = {
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "src_nav_bytes": SRC_NAV.stat().st_size,
        "src_nav_sha256": sha(SRC_NAV),
        "probe_bsp_bytes": OUT_BSP.stat().st_size,
        "probe_bsp_sha256": sha(OUT_BSP),
        "probe_nav_bytes": OUT_NAV.stat().st_size,
        "probe_nav_sha256": sha(OUT_NAV),
        "entities_before": len(before),
        "entities_after": len(ents),
        "logic_scripts": scripts,
        "nav_old_bsp_size": old_size,
        "nav_new_bsp_size": OUT_BSP.stat().st_size,
        "script_name": SCRIPT_NAME,
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

