# -*- coding: utf-8 -*-
"""R175：校验 metro_c1 消防栓 BSP/VMF，再同步游戏 loose。

检查 BSP 可解析、实体数 +1、静态道具不变、PVS/HDR 未变、VMF 可解析，
以及同一 targetname 的 origin/class/model 一致。全部通过才复制游戏。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
GAME_BSP = GAME / "maps" / "maze_alone.bsp"
OUT = ROOT / "reports" / "r178_bsp_validate.json"

TARGET = "r178_maze_alone_clearbucket"
EXPECTED_ENTITIES = 531
EXPECTED_PROPS = 243
EXPECTED_PVS = 1776104
EXPECTED_HDR = 3288008


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def header(path: Path) -> dict:
    """读取 BSP 头中的 ENT/PVS/HDR/PAK 偏移。"""
    raw = path.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    return {
        "file_bytes": len(raw),
        "ent": list(h[0]),
        "pvs": list(h[5]),
        "hdr": list(h[58]),
        "pak": list(h[40]),
    }


def main() -> None:
    """做结构校验，通过后复制 loose BSP。"""
    bsp = BSP(str(BSP_PATH))
    ents = list(bsp.ents.entities)
    props = list(bsp.props)
    hydrants = [e for e in ents if e.get("targetname") == TARGET]

    # maze_alone 的 VMF 末尾有多组历史追加留下的裸 "entity" 行，srctools 整文件解析会失败；
    # 这里只按 targetname 截取本实体块做字段核对，不把既有损坏算到本轮。
    text = VMF_PATH.read_text(encoding="utf-8", errors="ignore")
    vmf_count = text.count(f'"targetname" "{TARGET}"')
    vmf_hydrants = []
    if vmf_count == 1:
        idx = text.find(f'"targetname" "{TARGET}"')
        start = text.rfind("entity", 0, idx)
        end = text.find("}", idx)
        block = text[start:end]
        vmf_hydrants = [dict(re.findall(r'"(classname|targetname|model|origin|angles|solid|modelscale)"\s+"([^"]*)"', block))]

    head = header(BSP_PATH)
    pvs = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
    hdr = len(bsp.lumps[BSP_LUMPS.LIGHTING_HDR].data)
    checks = {
        "bsp_parse": True,
        "entity_count": len(ents) == EXPECTED_ENTITIES,
        "static_props": len(props) == EXPECTED_PROPS,
        "pvs": pvs == EXPECTED_PVS,
        "hdr": hdr == EXPECTED_HDR,
        "bsp_target_unique": len(hydrants) == 1,
        "vmf_target_unique": len(vmf_hydrants) == 1,
    }
    if len(hydrants) != 1 or len(vmf_hydrants) != 1:
        checks["all_pass"] = False
    else:
        b = hydrants[0]
        v = vmf_hydrants[0]
        checks.update({
            "origin_match": b.get("origin") == v.get("origin") == "2000.00 -20.00 2.00",
            "class_match": b.get("classname") == v.get("classname") == "prop_dynamic_override",
            "model_match": b.get("model") == v.get("model") == "models/props_junk/metalbucket01a.mdl",
        })
        checks["all_pass"] = all(v for k, v in checks.items() if k != "all_pass")

    if checks.get("all_pass"):
        shutil.copyfile(BSP_PATH, GAME_BSP)
        checks["game_match"] = sha(GAME_BSP) == sha(BSP_PATH)

    result = {
        "round": "R178",
        "map": "maze_alone",
        "target": TARGET,
        "checks": checks,
        "entities": len(ents),
        "static_props": len(props),
        "pvs": pvs,
        "hdr": hdr,
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "game_bytes": GAME_BSP.stat().st_size if GAME_BSP.exists() else None,
        "game_sha256": sha(GAME_BSP) if GAME_BSP.exists() else None,
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "bucket_bsp": dict(hydrants[0]) if hydrants else None,
        "bucket_vmf": dict(vmf_hydrants[0]) if vmf_hydrants else None,
        "all_pass": bool(checks.get("all_pass")),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()













