# -*- coding: utf-8 -*-
"""R243：metro_c3 防滑条实拍。单实例、1280×720、不键控、先读 console。"""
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
OUT = ROOT / "reports" / "r243_metro_c3_stair_nosing.png"
CONSOLE = ROOT / "reports" / "r243_metro_c3_camera_console.log"
AUDIT = ROOT / "reports" / "r243_metro_c3_camera_capture.json"
MAP = "metro_c3"
cap.MAP = MAP


def main() -> int:
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()

    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay", "+cl_showpos", "1", "+sv_cheats", "1", "+r_drawviewmodel", "0", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))

    hwnd = 0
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
    for _ in range(80):
        if cap.LOG.exists():
            t = cap.LOG.read_text(encoding="utf-8", errors="ignore")
            if "R243_CAM_POS" in t:
                ready = True
                break
        time.sleep(0.5)
    if not ready:
        print("CAMERA_POS_NOT_PRINTED")
        return 6
    time.sleep(3.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    known = [x for x in cap.console_errors(text) if "Invalid counterterrorist spawnpoint" in x]
    bad = [x for x in cap.console_errors(text) if x not in known]
    print("PRE_BAD", bad, "KNOWN", known,
          "LOAD", text.count("R243_CAM_SCRIPT_LOAD"), "THINK", text.count("R243_CAM_THINK_START"))
    if bad:
        print("CONSOLE_ERROR_ABORT")
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        return 4
    if "R243_CAM_SCRIPT_LOAD" not in text:
        print("CAMERA_SCRIPT_NOT_LOADED")
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        return 5

    cap.focus(hwnd)
    time.sleep(1.0)
    size = cap.screenshot(hwnd, OUT)
    shutil.copy2(cap.LOG, CONSOLE)
    audit = {
        "map": MAP,
        "screenshot": str(OUT),
        "size": list(size),
        "console": str(CONSOLE),
        "console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
        "map_lines": text.count(f"Map: {MAP}"),
        "cam_script_load": text.count("R243_CAM_SCRIPT_LOAD"),
        "cam_script_think": text.count("R243_CAM_THINK_START"),
        "cam_pos_line": [x for x in text.splitlines() if "R243_CAM_POS" in x][:2],
        "cam_ang_line": [x for x in text.splitlines() if "R243_CAM_ANG" in x][:2],
        "console_bad": bad,
        "console_known": known,
        "fatal": text.count("FATAL ERROR"),
        "dct_warning": text.count("missing stringtable dictionary"),
        "pass": not bad and text.count(f"Map: {MAP}") == 1 and "R243_CAM_SCRIPT_LOAD" in text,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0 if audit["pass"] else 7


if __name__ == "__main__":
    raise SystemExit(main())


