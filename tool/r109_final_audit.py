# -*- coding: utf-8 -*-
"""R109：汇总跨包立面同步、c2 实拍、console 与 BSP 审计。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
PROJECT = Path(r"C:\Users\<user>\Doubao\chats\2026-10-08\new-chat-2")
MAPS = ROOT / "maps"
REPORTS = ROOT / "reports"
NAMES = [
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
]


def sha256(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vmf_path(name: str) -> Path:
    """按历史目录布局找到地图 VMF。"""
    for p in (MAPS / "campaign" / f"{name}.vmf", MAPS / f"{name}.vmf"):
        if p.exists():
            return p
    raise FileNotFoundError(name)


def office_stats() -> dict:
    """统计 15 图里面板材质实际被多少 brush 面使用。"""
    out = {}
    for name in NAMES:
        v = VMF.parse(vmf_path(name))
        out[name] = {
            "office_faces": sum(
                1 for b in v.brushes for s in b
                if s.mat.lower() == "coord2map/city_facade_office"
            ),
            "entities": len(v.entities),
            "brushes": len(v.brushes),
        }
    return out


def main() -> None:
    """合并 R109 包审计、c2 地图/控制台/实拍审计。"""
    base = json.loads((REPORTS / "r109_facade_sync_audit.json").read_text(encoding="utf-8"))
    c2_vmf = MAPS / "campaign" / "skyscraper_c2.vmf"
    c2_bsp = MAPS / "campaign" / "skyscraper_c2.bsp"
    c2_game_bsp = GAME / "maps" / "skyscraper_c2.bsp"
    shot = REPORTS / "r109_c2_walk_normal.png"
    log = (GAME / "console.log").read_text(errors="ignore")
    bad = {k: log.count(k) for k in (
        "Error reading material", "Material not found", "No Steam logon",
        "invalid minor version", "invalid full header",
    )}
    result = {
        **base,
        "target_map_metrics": {
            "vmf_bytes": c2_vmf.stat().st_size,
            "vmf_sha256": sha256(c2_vmf),
            "bsp_source_bytes": c2_bsp.stat().st_size,
            "bsp_source_sha256": sha256(c2_bsp),
            "bsp_game_bytes": c2_game_bsp.stat().st_size,
            "bsp_game_sha256": sha256(c2_game_bsp),
            "bsp_source_game_same": sha256(c2_bsp) == sha256(c2_game_bsp),
            "bsp_written_this_round": False,
        },
        "facade_usage": office_stats(),
        "console": {
            "map_line": "Map: skyscraper_c2" in log,
            "map_line_count": log.count("Map: skyscraper_c2"),
            "bad_counts": bad,
            "connection_ok": "Connection to Steam servers successful" in log,
        },
        "evidence": {
            "screenshot": str(shot),
            "screenshot_size": list(Image.open(shot).size),
            "console_excerpt": str(REPORTS / "r109_console_excerpt.txt"),
            "report": str(PROJECT / "R109_天际线c2_跨包立面同步.md"),
        },
        "caveats": [
            "c2 街面低机位未稳定取得；最终采用正常走路后的仰视楼体帧，白面近景/玻璃反射帧未作为证据",
            "三套战役包内旧立面副本已同步；这不会改变 c2 的 BSP，c1/c2/c3 视觉收益来自 R108 的共享材质",
            "metro_c2 仍缺一次专门实质优化，15 图实质覆盖按 14/15 记账",
        ],
    }
    out = REPORTS / "r109_final_audit.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "audit": str(out),
        "map": result["console"]["map_line"],
        "bad": bad,
        "shot": result["evidence"]["screenshot_size"],
        "office": {k: v["office_faces"] for k, v in result["facade_usage"].items() if v["office_faces"]},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
