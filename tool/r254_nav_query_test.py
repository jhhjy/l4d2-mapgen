# -*- coding: utf-8 -*-
"""R254：只读查询候选 NAV 的钢梯 nav 面与连通性。"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "maze_alone"
BSP = L4D / "maps" / f"{MAP}.bsp"
NAV = L4D / "maps" / f"{MAP}.nav"
CONSOLE = L4D / "console.log"
QUERY_BSP = ROOT / "maps" / "_r254_nav_query.bsp"
CAND_NAV = ROOT / "maps" / "_r254_nav_marks_result.nav"
PROJECT_BSP = ROOT / "maps" / f"{MAP}.bsp"
PROJECT_NAV = ROOT / "maps" / f"{MAP}.nav"
NUT_SRC = ROOT / "tool" / "r254_nav_query.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r254_nav_query.nut"
OUT_CONSOLE = ROOT / "reports" / "r254_nav_query_console.log"
OUT_JSON = ROOT / "reports" / "r254_nav_query_audit.json"
BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "missing stringtable dictionary",
       "Unable to load", "Failed to load", "Material not found", "not precached", "CModelLoader")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r254_nav_query_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    restored = False
    for src, name in ((BSP, "game_bsp_pre.bsp"), (NAV, "game_nav_pre.nav"),
                      (PROJECT_BSP, "project_bsp_pre.bsp"), (PROJECT_NAV, "project_nav_pre.nav")):
        if src.exists():
            shutil.copy2(src, backup / name)
    try:
        if not QUERY_BSP.exists() or not CAND_NAV.exists():
            raise RuntimeError("查询探针或候选 NAV 不存在")
        shutil.copy2(QUERY_BSP, BSP)
        # 候选 NAV 头同步到查询探针 BSP 的真实大小。
        nav = bytearray(CAND_NAV.read_bytes())
        struct.pack_into("<I", nav, 12, QUERY_BSP.stat().st_size)
        NAV.write_bytes(nav)
        shutil.copy2(NUT_SRC, NUT_DST)
        if CONSOLE.exists():
            CONSOLE.unlink()
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay", "+map", MAP, "coop",
        ], cwd=str(GAME))
        loaded = False
        for _ in range(240):
            time.sleep(0.5)
            if CONSOLE.exists():
                t = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in t:
                    loaded = True
                    break
        if not loaded:
            raise RuntimeError("地图没加载")
        done = False
        for _ in range(120):
            time.sleep(0.5)
            t = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R254_QUERY_DONE" in t:
                done = True
                break
        if not done:
            raise RuntimeError("NAV 查询没有完成")
        time.sleep(2.0)
        t = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad = [p for p in BAD if p in t]
        proc.kill()
        time.sleep(2.0)
        proc = None
        shutil.copy2(PROJECT_BSP, BSP)
        shutil.copy2(PROJECT_NAV, NAV)
        restored = True
        result = {
            "loaded": loaded,
            "done": done,
            "console_bad": bad,
            "candidate_nav_bytes": CAND_NAV.stat().st_size,
            "candidate_nav_sha": sha(CAND_NAV),
            "query_lines": [x for x in t.splitlines() if x.startswith("R254_QUERY")],
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        if proc is not None:
            proc.kill()
            time.sleep(1.0)
        if not restored:
            shutil.copy2(PROJECT_BSP, BSP)
            shutil.copy2(PROJECT_NAV, NAV)


if __name__ == "__main__":
    raise SystemExit(main())
