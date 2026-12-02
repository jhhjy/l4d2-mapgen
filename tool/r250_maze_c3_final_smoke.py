# -*- coding: utf-8 -*-
"""R250 正式 smoke：载入低台版 maze_c3，默认出生点截图 1280×720。

单实例、不切菜单、不键控；先清空旧 console，载入后读 console 再截图。
"""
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
OUT = ROOT / "reports" / "r250_maze_c3_default.png"
CONSOLE = ROOT / "reports" / "r250_maze_c3_final_console.log"
AUDIT = ROOT / "reports" / "r250_maze_c3_final_smoke.json"
MAP = "maze_c3"
cap.MAP = MAP


def main() -> int:
    """启动一次游戏并验证载入。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay", "+map", MAP,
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
        # 等场景稳定；同时暴露可能的换关/崩溃。
        time.sleep(18.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        known = [
            x for x in cap.console_errors(text)
            if "Invalid counterterrorist spawnpoint" in x
            or "missing stringtable dictionary" in x
        ]
        bad = [x for x in cap.console_errors(text) if x not in known]
        shutil.copy2(cap.LOG, CONSOLE)
        cap.focus(hwnd)
        size = cap.screenshot(hwnd, OUT)
        audit = {
            "map": MAP,
            "screenshot": str(OUT),
            "size": list(size),
            "console": str(CONSOLE),
            "console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
            "map_lines": text.count(f"Map: {MAP}"),
            "credits_lines": text.count("Map: credits"),
            "fatal": text.count("FATAL ERROR"),
            "extents_error": text.count("Map coordinate extents are too large"),
            "stringtable_warning": text.count("missing stringtable dictionary"),
            "console_bad": bad,
            "console_known": known,
            "camera_script_remains": ("r250_camera" in text),
            "pass": (not bad and text.count(f"Map: {MAP}") == 1
                     and text.count("Map: credits") == 0
                     and "Map coordinate extents are too large" not in text
                     and "r250_camera" not in text),
        }
        AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return 0 if audit["pass"] else 7
    finally:
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        time.sleep(1.0)


if __name__ == "__main__":
    raise SystemExit(main())
