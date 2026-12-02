# -*- coding: utf-8 -*-
"""R242 metro_c3 默认出生帧取证：单实例、1280×720、不键控、先读 console。"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = sys.argv[1] if len(sys.argv) > 1 else "metro_c3"
TAG = sys.argv[2] if len(sys.argv) > 2 else "before"
OUT = ROOT / "reports" / f"r242_{MAP}_{TAG}.png"
CONSOLE = ROOT / "reports" / f"r242_{MAP}_{TAG}_console.log"
AUDIT = ROOT / "reports" / f"r242_{MAP}_{TAG}_console.json"
cap.MAP = MAP


def main() -> int:
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay", "+map", MAP,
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
    time.sleep(18.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    known = [x for x in cap.console_errors(text) if "Invalid counterterrorist spawnpoint" in x]
    bad = [x for x in cap.console_errors(text) if x not in known]
    if cap.LOG.exists():
        cap.LOG.replace(CONSOLE)
    if bad:
        print(f"CONSOLE_ERROR_ABORT {bad}")
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        return 4
    cap.focus(hwnd)
    size = cap.screenshot(hwnd, OUT)
    audit = {
        "map": MAP,
        "console": str(CONSOLE),
        "console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
        "map_lines": text.count(f"Map: {MAP}"),
        "console_bad": bad,
        "console_known": known,
        "fatal": text.count("FATAL ERROR"),
        "screenshot": str(OUT),
        "size": list(size),
        "pass": not bad and text.count(f"Map: {MAP}") == 1,
    }
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0 if audit["pass"] else 5


if __name__ == "__main__":
    raise SystemExit(main())
