# -*- coding: utf-8 -*-
"""R254：只读机位实拍楼梯井东侧朝西看的钢梯。"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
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
PROBE_BSP = ROOT / "maps" / "_r254_view.bsp"
PROBE_NAV = ROOT / "maps" / "_r254_view.nav"
PROJECT_BSP = ROOT / "maps" / f"{MAP}.bsp"
PROJECT_NAV = ROOT / "maps" / f"{MAP}.nav"
NUT_SRC = ROOT / "tool" / "r254_view.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r254_view.nut"
OUT_PNG = ROOT / "reports" / "r254_maze_alone_stairwell_view.png"
OUT_CONSOLE = ROOT / "reports" / "r254_view_console.log"
OUT_JSON = ROOT / "reports" / "r254_view_audit.json"
BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "missing stringtable dictionary",
       "Unable to load", "Failed to load", "Material not found", "not precached", "CModelLoader")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r254_view_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    restored = False
    for src, name in ((BSP, "game_bsp_pre.bsp"), (NAV, "game_nav_pre.nav"),
                      (PROJECT_BSP, "project_bsp_pre.bsp"), (PROJECT_NAV, "project_nav_pre.nav")):
        if src.exists():
            shutil.copy2(src, backup / name)
    try:
        shutil.copy2(PROBE_BSP, BSP)
        shutil.copy2(PROBE_NAV, NAV)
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
        view_ok = False
        for _ in range(30):
            time.sleep(0.5)
            t = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R254_VIEW_POS" in t:
                view_ok = True
                break
        if not view_ok:
            raise RuntimeError("机位脚本没有生效")
        bad = [p for p in BAD if p in CONSOLE.read_text(encoding="utf-8", errors="ignore")]
        if bad:
            raise RuntimeError(f"console 有致命错误：{bad}")
        time.sleep(5.0)
        sys.path.insert(0, str(ROOT / "tool"))
        import ctypes
        import r144_launch_capture as cap
        user32 = ctypes.windll.user32

        def find_window() -> int:
            found = []

            @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            def cb(h, _):
                title = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(h, title, 256)
                if "Left 4 Dead 2" in title.value:
                    found.append(h)
                return True
            user32.EnumWindows(cb, 0)
            return found[0] if found else 0

        hwnd = 0
        for _ in range(20):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        size = cap.screenshot(hwnd, OUT_PNG)
        t = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        proc.kill()
        time.sleep(2.0)
        proc = None
        shutil.copy2(PROJECT_BSP, BSP)
        shutil.copy2(PROJECT_NAV, NAV)
        restored = True
        result = {
            "loaded": loaded,
            "view_ok": view_ok,
            "console_bad": bad,
            "screenshot": {"path": str(OUT_PNG), "size": list(size), "bytes": OUT_PNG.stat().st_size,
                           "sha256": sha(OUT_PNG)},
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
