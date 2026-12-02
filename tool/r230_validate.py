# -*- coding: utf-8 -*-
"""R230 审计：确认 metro_c1 的 ENT 注入实体、VMF 唯一性与 console 干净。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = ROOT / "maps/campaign/metro_c1.bsp"
VMF = ROOT / "maps/campaign/metro_c1.vmf"
LOG = ROOT / "reports/r230_console.log"
OUT = ROOT / "reports/r230_metro_lamp_validate.json"
TARGET = "r230_metro_c1_spawn_lamp"


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """写结构化审计。"""
    raw = BSP.read_bytes()
    ent_off, ent_len, version, checksum = struct.unpack_from("<iiii", raw, 12)
    ent = raw[ent_off:ent_off + ent_len].decode("utf-8", "ignore")
    count = ent.count(f'"targetname" "{TARGET}"')
    block = next((b for b in re.findall(r"\{[^{}]*\}", ent) if TARGET in b), "")
    vmf = VMF.read_text(encoding="utf-8", errors="ignore")
    log = LOG.read_text(encoding="utf-8", errors="ignore")
    bad = [p for p in ("Host_Error", "Engine Error", "CMapLoaderHelper", "missing stringtable dictionary",
                       "MapEntity_ParseAllEntities", "found entity when expecting") if p in log]
    result = {
        "round": "R230",
        "map": "metro_c1",
        "change": "spawn-room ceiling light fixture",
        "entity": {
            "targetname": TARGET,
            "classname": re.search(r'"classname" "([^"]+)"', block).group(1) if block else None,
            "origin": re.search(r'"origin" "([^"]+)"', block).group(1) if block else None,
            "modelscale": re.search(r'"modelscale" "([^"]+)"', block).group(1) if block else None,
            "bsp_count": count,
            "vmf_count": vmf.count(f'"targetname" "{TARGET}"'),
        },
        "bsp": {
            "bytes": BSP.stat().st_size,
            "sha256": sha(BSP),
            "ent_bytes": ent_len,
            "version": version,
            "game_bytes": (GAME / "maps/metro_c1.bsp").stat().st_size,
            "game_sha256": sha(GAME / "maps/metro_c1.bsp"),
            "game_match": sha(BSP) == sha(GAME / "maps/metro_c1.bsp"),
        },
        "nav": {
            "bytes": (GAME / "maps/metro_c1.nav").stat().st_size,
            "sha256": sha(GAME / "maps/metro_c1.nav"),
        },
        "console": {"bytes": LOG.stat().st_size, "bad": bad, "map_loaded": "Map: metro_c1" in log},
        "evidence": [
            "reports/r230_metro_context_before.png",
            "reports/r230_metro_context_after.png",
            "reports/r230_metro_spawn_lamp_after.png",
        ],
        "limitations": [
            "lamp model is a frameless recessed panel; oblique view reads thin",
            "no BOT/gameplay regression",
            "VPK remains frozen",
        ],
        "all_pass": count == 1 and vmf.count(f'"targetname" "{TARGET}"') == 1 and not bad and "Map: metro_c1" in log,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
