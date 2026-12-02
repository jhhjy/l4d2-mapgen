# -*- coding: utf-8 -*-
"""R241 终包 smoke：正式 map（无 camera 实体）单实例载入，读 console 审计。"""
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
CONSOLE = ROOT / "reports" / "r241_maze_alone_final_console.log"
AUDIT = ROOT / "reports" / "r241_maze_alone_final_console.json"
MAP = "maze_alone"
cap.MAP = MAP


def main() -> int:
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(120):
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
    time.sleep(12.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    known = [x for x in cap.console_errors(text) if "Invalid counterterrorist spawnpoint" in x]
    bad = [x for x in cap.console_errors(text) if x not in known]
    shutil.copy2(cap.LOG, CONSOLE)
    audit = {
        "map": MAP,
        "console": str(CONSOLE),
        "console_bytes": cap.LOG.stat().st_size if cap.LOG.exists() else 0,
        "map_lines": text.count(f"Map: {MAP}"),
        "camera_script_remains": "logic_script executing script: r241_camera" in text,
        "stringtable_warning": text.count("missing stringtable dictionary"),
        "fatal": text.count("FATAL ERROR"),
        "console_bad": bad,
        "console_known": known,
        "pass": not bad and text.count(f"Map: {MAP}") == 1,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0 if audit["pass"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
