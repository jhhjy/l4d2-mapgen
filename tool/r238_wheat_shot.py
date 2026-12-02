# -*- coding: utf-8 -*-
"""R238：wheat_c1 出生点实拍（不带相机，只验证雨与载入）。"""
from __future__ import annotations

import atexit
import shutil
import subprocess
import sys
import time
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "wheat_c1"
cap.MAP = MAP
VPK = cap.GAME_DIR / "left4dead2" / "addons" / "wheat_campaign.vpk"
VPK_TMP = VPK.with_suffix(".vpk.r238tmp")
MOVED = False


def restore_vpk() -> None:
    """恢复被临时移走的 VPK。"""
    if not MOVED:
        return
    if VPK.exists():
        VPK.unlink()
    if VPK_TMP.exists():
        VPK_TMP.rename(VPK)


atexit.register(restore_vpk)


def main() -> int:
    """启动、等待、截图、复制 console。"""
    global MOVED
    tag = sys.argv[1] if len(sys.argv) > 1 else "after"
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    shutil.copy2(ROOT / "maps" / "campaign" / "wheat_c1.bsp", cap.GAME_DIR / "left4dead2" / "maps" / "wheat_c1.bsp")
    if VPK.exists():
        if VPK_TMP.exists():
            VPK_TMP.unlink()
        VPK.rename(VPK_TMP)
        MOVED = True
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(90):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(2.0)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    time.sleep(15.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    out = ROOT / "reports" / f"r238_wheat_c1_{tag}.png"
    screenshot(hwnd, out)
    shutil.copy2(cap.LOG, ROOT / "reports" / f"r238_wheat_c1_{tag}_console.log")
    print("CONSOLE_BYTES", len(text), "MAP", text.count("Map: wheat_c1"))
    print("EXTENTS", text.count("Map coordinate extents"), "FATAL", text.count("FATAL ERROR"),
          "HOST_END", text.count("Host_EndGame"))
    print("RAIN_MARK", text.count("[r88 wheat_c1]"), "LEGACY", text.count("[r88 weather]"))
    print("SAVED", out)
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
