# -*- coding: utf-8 -*-
"""R257：从正式 skyscraper_c2.bsp 复制临时 NAV/BOT 探针 BSP。

做法与 R253 相同：只复制一份临时 BSP，在 ENTITIES lump 追加一个
logic_script 实体，指向 r259_door_cam.nut；不重编译、不碰正式 VMF/BSP。
这样保留原地图的几何、光照、PAK/DCT，只额外增加一个脚本实体。
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import zipfile
from pathlib import Path

from srctools import Entity
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OUT_BSP = ROOT / "maps" / "_r259_door_probe.bsp"
OUT_JSON = ROOT / "reports" / "r259_door_probe_bsp.json"
SCRIPT_NAME = "r259_door_cam"
HEADER = 12
PAK_INDEX = 40
DCT_NAME = "stringtable_dictionary.dct"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_info(raw: bytes):
    """读取 BSP 内部 PAK 的 off/length 与 zip 条目。"""
    off, length, ver, four = struct.unpack_from("<iiii", raw, HEADER + PAK_INDEX * 16)
    pak = raw[off:off + length]
    names = []
    dct_bytes = 0
    try:
        z = zipfile.ZipFile(io.BytesIO(pak))
        names = z.namelist()
        if DCT_NAME in names:
            dct_bytes = len(z.read(DCT_NAME))
    except Exception:
        pass
    return off, length, ver, four, names, dct_bytes


def main() -> int:
    src_hash = sha(SRC_BSP)
    if OUT_BSP.exists():
        OUT_BSP.unlink()

    # 关键：只复制，不打开正式 BSP 写回；所有实体改动只落在 _r259_door_probe.bsp。
    shutil.copy2(SRC_BSP, OUT_BSP)
    before = pak_info(OUT_BSP.read_bytes())

    bsp = BSP(OUT_BSP)
    ents_before = list(bsp.ents.entities)
    # 正式图已有 urban_random 与 r88_weather_urban 两个 logic_script；
    # 允许追加，但必须保证本次探针脚本名唯一，避免误跑旧探针。
    if any(e.get("vscripts") == SCRIPT_NAME for e in ents_before):
        raise RuntimeError("正式 BSP 已有同名探针脚本，拒绝重复注入")

    # 用 R251 检修台顶面作为脚本实体原点；logic_script 不参与碰撞。
    probe_ent = Entity(bsp.ents, keys={
        "classname": "logic_script",
        "origin": "-2900 -230 376",
        "vscripts": SCRIPT_NAME,
        "spawnflags": "0",
    })
    bsp.ents.add_ent(probe_ent)
    bsp.save()

    # 重新读取临时 BSP，确认脚本唯一，并且正式 BSP 哈希未变。
    check = BSP(OUT_BSP)
    ents_after = list(check.ents.entities)
    scripts = [e.get("vscripts") for e in ents_after if e["classname"] == "logic_script"]
    if SCRIPT_NAME not in scripts:
        raise RuntimeError(f"脚本实体注入失败：{scripts}")
    if len(ents_after) != len(ents_before) + 1:
        raise RuntimeError(f"实体数量异常：{len(ents_before)} -> {len(ents_after)}")
    if sha(SRC_BSP) != src_hash:
        raise RuntimeError("正式 BSP 被意外修改")

    after = pak_info(OUT_BSP.read_bytes())
    if DCT_NAME not in after[4]:
        raise RuntimeError(f"探针 BSP 丢失 DCT：{after[4]}")

    result = {
        "src_bsp_bytes": SRC_BSP.stat().st_size,
        "src_bsp_sha256": src_hash,
        "probe_bsp_bytes": OUT_BSP.stat().st_size,
        "probe_bsp_sha256": sha(OUT_BSP),
        "entities_before": len(ents_before),
        "entities_after": len(ents_after),
        "logic_scripts": scripts,
        "src_pak": {"off": before[0], "length": before[1], "version": before[2], "four": before[3],
                    "entries": before[4], "dct_bytes": before[5]},
        "probe_pak": {"off": after[0], "length": after[1], "version": after[2], "four": after[3],
                       "entries": after[4], "dct_bytes": after[5]},
        "script_name": SCRIPT_NAME,
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
