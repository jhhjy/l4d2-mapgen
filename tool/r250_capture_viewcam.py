# -*- coding: utf-8 -*-
"""R250：point_viewcontrol 机位截图；玩家留在出生点，不改位置。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
MAP = "maze_c3"
cap.MAP = MAP
OUT = ROOT / "reports" / "r250_maze_c3_lowdeck_after_view.png"
CONSOLE = ROOT / "reports" / "r250_maze_c3_viewcam_console.log"
AUDIT = ROOT / "reports" / "r250_maze_c3_viewcam_capture.json"
KEEP_BSP = BACKUP / "game_maze_c3_view_post.bsp"
KEEP_NAV = BACKUP / "game_maze_c3_view_post.nav"


def main() -> int:
    """启动游戏、等待 viewcontrol、截图并恢复正式 BSP/NAV。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay",
        "+cl_showpos", "1", "+r_drawviewmodel", "0", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    try:
        for _ in range(150):
            hwnd = cap.find_window()
            if hwnd:
                break
            time.sleep(0.6)
        if not hwnd:
            print("NO_GAME_WINDOW")
            return 2
        if not cap.wait_map():
            print("MAP_LINE_WAIT_FAIL")
            return 3
        ready = False
        for _ in range(100):
            if cap.LOG.exists():
                t = cap.LOG.read_text(encoding="utf-8", errors="ignore")
                if "r250_view" in t or "Map: maze_c3" in t:
                    ready = True
                    break
            time.sleep(0.5)
        time.sleep(22.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = cap.console_errors(text)
        shutil.copy2(cap.LOG, CONSOLE)
        cap.focus(hwnd)
        time.sleep(1.0)
        size = cap.screenshot(hwnd, OUT)
        audit = {
            "round": "R250",
            "map": MAP,
            "screenshot": str(OUT),
            "size": list(size),
            "console": str(CONSOLE),
            "console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
            "map_lines": text.count(f"Map: {MAP}"),
            "credits_lines": text.count("Map: credits"),
            "console_bad": bad,
            "fatal": text.count("FATAL ERROR"),
            "dct_warning": text.count("missing stringtable dictionary"),
            "view_script_remains": "r250_camera" in text,
            "pass": (not bad and text.count(f"Map: {MAP}") == 1
                     and text.count("Map: credits") == 0
                     and "r250_camera" not in text),
        }
        AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return 0 if audit["pass"] else 7
    finally:
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        time.sleep(1.0)
        if KEEP_BSP.exists():
            shutil.copy2(KEEP_BSP, GAME / "maps" / "maze_c3.bsp")
        if KEEP_NAV.exists():
            shutil.copy2(KEEP_NAV, GAME / "maps" / "maze_c3.nav")
        script = GAME / "scripts" / "vscripts" / "r250_camera.nut"
        if script.exists():
            script.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
