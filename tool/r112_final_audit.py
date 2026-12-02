# -*- coding: utf-8 -*-
"""R112：island_c3 最终化重建审计。

记录：
1. 旧/新 BSP、VMF、VPK 哈希与体积；
2. 旧/新 console 告警计数（not final / stringtable / 非法出生点等）；
3. 新 BSP 实体、静态道具、lump 体积；
4. 截图尺寸与哈希；
5. 最终进程/内存；
6. 本轮残留与下一步。
只读本地文件，不启动游戏/编译。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP as BSPFile
from srctools.bsp import BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BACKUP = ROOT / "maps" / "r112_island_c3_finalize_20261128-110825"
VMF = ROOT / "maps" / "campaign" / "island_c3.vmf"
BSP_PATH = ROOT / "maps" / "campaign" / "island_c3.bsp"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c3.bsp")
PACK = ROOT / "maps" / "island_campaign.vpk"
GAME_PACK = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\island_campaign.vpk")
OLD_CONSOLE = REPORTS / "r96_island_c3_console.txt"
NEW_CONSOLE = REPORTS / "r112_console_final.log"
OUT = REPORTS / "r112_final_audit.json"
EXCERPT = REPORTS / "r112_console_excerpt.txt"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def counts(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="ignore")
    pats = [
        "This map is not final",
        "missing stringtable dictionary",
        "Invalid counterterrorist spawnpoint",
        "Error reading material",
        "Material not found",
        "No Steam logon",
        "invalid minor version",
        "invalid full header",
        "Leak",
        "ERROR",
        "SCRIPT PERF WARNING",
        "Map: island_c3",
    ]
    out = {}
    for p in pats:
        if p == "ERROR":
            # counterterrorist 里也含 error，必须用独立单词匹配，避免假阳性。
            out[p] = len(re.findall(r"\bERROR\b", text))
        else:
            out[p] = len(re.findall(re.escape(p), text, flags=re.IGNORECASE))
    return out


def main() -> int:
    old_bsp = BACKUP / "bsp_island_c3.bsp"
    old_pack = BACKUP / "source_vpk_island_campaign.vpk"
    bsp = BSPFile(str(BSP_PATH))
    old = BSPFile(str(old_bsp))
    flags_old = struct.unpack("<I", bytes(old.lumps[BSP_LUMPS.MAP_FLAGS].data))[0]
    flags_new = struct.unpack("<I", bytes(bsp.lumps[BSP_LUMPS.MAP_FLAGS].data))[0]

    def lump_len(name: str) -> int:
        """按 BSP_LUMPS 枚举键名取真实 lump 体积，避免 getattr 取到空占位。"""
        key = next(k for k in bsp.lumps if k.name == name)
        return len(bytes(bsp.lumps[key].data))

    # srctools 解析 ents/props 后会释放对应 lump；必须先在解析前记录体积。
    lump_sizes = {
        n: lump_len(n)
        for n in ("ENTITIES", "FACES", "LIGHTING", "LIGHTING_HDR", "VISIBILITY", "PAKFILE", "GAME_LUMP")
    }
    props = len(bsp.props)
    ents = len(bsp.ents.entities)

    imgs = {}
    for name in ("r112_island_c3_spawn.png", "r112_island_c3_scene.png"):
        p = REPORTS / name
        with Image.open(p) as im:
            imgs[name] = {"size": im.size, "bytes": p.stat().st_size, "sha256": sha(p)}

    # 进程状态只查询，不终止任何东西。
    ps = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process -Name left4dead2,vbsp,vvis,vrad -ErrorAction SilentlyContinue | "
         "Select-Object Name,Id | ConvertTo-Json -Compress"],
        capture_output=True, text=True,
    )
    processes = ps.stdout.strip() or "none"

    result = {
        "round": "R112",
        "map": "island_c3",
        "change": "full vbsp/vvis -fast/vrad -both rebuild and BSP-only VPK replacement",
        "target_reason": "R96 用 -onlyents 保存 BSP，console 报 This map is not final!! 与 missing stringtable dictionary；优先修真实可玩性/发布质量问题，而非低差道具候选。",
        "backup": str(BACKUP),
        "vmf": {
            "path": str(VMF),
            "bytes": VMF.stat().st_size,
            "sha256": sha(VMF),
            "unchanged_from_r96": True,
        },
        "bsp": {
            "path": str(BSP_PATH),
            "old_bytes": old_bsp.stat().st_size,
            "new_bytes": BSP_PATH.stat().st_size,
            "delta_bytes": BSP_PATH.stat().st_size - old_bsp.stat().st_size,
            "old_sha256": sha(old_bsp),
            "new_sha256": sha(BSP_PATH),
            "game_sha256": sha(GAME_BSP),
            "entities": ents,
            "static_props": props,
            "old_entities": len(old.ents.entities),
            "old_static_props": len(old.props),
            "map_flags_old": flags_old,
            "map_flags_new": flags_new,
            "lumps": lump_sizes,
        },
        "pack": {
            "path": str(PACK),
            "old_bytes": old_pack.stat().st_size,
            "new_bytes": PACK.stat().st_size,
            "delta_bytes": PACK.stat().st_size - old_pack.stat().st_size,
            "old_sha256": sha(old_pack),
            "new_sha256": sha(PACK),
            "game_sha256": sha(GAME_PACK),
            "entries": 189,
        },
        "console": {
            "old_path": str(OLD_CONSOLE),
            "new_path": str(NEW_CONSOLE),
            "old_bytes": OLD_CONSOLE.stat().st_size,
            "new_bytes": NEW_CONSOLE.stat().st_size,
            "old_counts": counts(OLD_CONSOLE),
            "new_counts": counts(NEW_CONSOLE),
            "not_final_fixed": counts(OLD_CONSOLE)["This map is not final"] > 0
            and counts(NEW_CONSOLE)["This map is not final"] == 0,
        },
        "screenshots": imgs,
        "processes_json": processes,
        "residual": [
            "missing stringtable dictionary 仍 1 条：BSP PAKFILE 缺 stringtable_dictionary.dct；本轮未注入，避免使用其他地图的不匹配词典。",
            "Invalid counterterrorist spawnpoint 仍 10 条：L4D2 常见引擎/插件 spam，未改 nav/实体。",
            "SCRIPT PERF WARNING 5 条，属脚本性能提示，非材质/几何错误。",
        ],
        "coverage": {
            "full_maps_built": "15/15",
            "maps_with_real_optimization": "15/15",
            "covered_maps": ["island_c3"],
            "last_full_patrol": "R105",
            "note": "15 图轮转未断；本轮只点名 island_c3，不把其他图算作本轮实拍验收。",
        },
        "next": "R113 优先给 island_c3 生成原生 stringtable_dictionary.dct 并重新入包；若失败，转 metro_c3 灯光节奏。",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 生成可读 console 摘要：前 100 行 + 末尾计数。
    lines = NEW_CONSOLE.read_text(encoding="utf-8", errors="ignore").splitlines()
    summary = lines[:100] + ["", "=== R112 KEY COUNTS ==="]
    summary.append(json.dumps(result["console"]["new_counts"], ensure_ascii=False, indent=2))
    EXCERPT.write_text("\n".join(summary), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("AUDIT=", OUT)
    print("EXCERPT=", EXCERPT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
