# -*- coding: utf-8 -*-
"""R248：粉色材质诊断截图，确认 c1 岸线面是否绑定 island_damp。

单实例、1280×720；诊断后恢复正式 BSP/NAV 并删除诊断资源。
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
OUT = ROOT / "reports" / "r248_island_c1_diag_red.png"
CONSOLE = ROOT / "reports" / "r248_island_c1_diag_console.log"
AUDIT = ROOT / "reports" / "r248_island_c1_diag_capture.json"
MAP = "island_c1"
cap.MAP = MAP


def main() -> int:
    """启动诊断包并截图。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay",
        "+cl_showpos", "1", "+sv_cheats", "1", "+r_drawviewmodel", "0", "+map", MAP,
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
                if "R248_CAM_POS" in t:
                    ready = True
                    break
            time.sleep(0.5)
        if not ready:
            print("CAMERA_POS_NOT_PRINTED")
            return 6
        time.sleep(5.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        known = [
            x for x in cap.console_errors(text)
            if "Invalid counterterrorist spawnpoint" in x
            or "missing stringtable dictionary" in x
        ]
        bad = [x for x in cap.console_errors(text) if x not in known]
        print("PRE_BAD", bad, "KNOWN", known)
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 4
        cap.focus(hwnd)
        time.sleep(1.0)
        size = cap.screenshot(hwnd, OUT)
        shutil.copy2(cap.LOG, CONSOLE)
        audit = {
            "map": MAP,
            "purpose": "pink debug material binds to island_damp faces",
            "screenshot": str(OUT),
            "size": list(size),
            "console": str(CONSOLE),
            "console_bytes": CONSOLE.stat().st_size,
            "console_bad": bad,
            "fatal": text.count("FATAL ERROR"),
            "pass": not bad and size == (1280, 720),
        }
        AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return 0 if audit["pass"] else 7
    finally:
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        time.sleep(1.0)


if __name__ == "__main__":
    raise SystemExit(main())
