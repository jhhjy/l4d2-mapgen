# -*- coding: utf-8 -*-
"""R237：载入带自动相机的 c2，等待脚本锁定视角后截图。"""
from __future__ import annotations

import atexit
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap
from r126_capture import screenshot

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "island_c3"
cap.MAP = MAP
VPK = cap.GAME_DIR / "left4dead2" / "addons" / "island_campaign.vpk"
VPK_TMP = VPK.with_suffix(".vpk.r236tmp")
MOVED = False


def restore_vpk() -> None:
    """把临时移走的 VPK 放回 addons。"""
    if not MOVED:
        return
    if VPK.exists():
        VPK.unlink()
    if VPK_TMP.exists():
        VPK_TMP.rename(VPK)


atexit.register(restore_vpk)


def main() -> int:
    """启动、等待相机、截图。"""
    global MOVED
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    shutil.copy2(ROOT / "maps" / "campaign" / "island_c3.bsp", cap.GAME_DIR / "left4dead2" / "maps" / "island_c3.bsp")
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
    time.sleep(24.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    print("CONSOLE_BYTES", len(text), "CAM_ENABLED", "R237_CAM_ENTFIRE" in text)
    if "R237_CAM_ENTFIRE" not in text:
        print("NO_CAM", text[-600:])
        return 4
    out = ROOT / "reports" / "r237_c3_sea_before_0.png"
    screenshot(hwnd, out)
    print("SAVED", out)
    time.sleep(2.0)
    out2 = ROOT / "reports" / "r237_c3_sea_before_1.png"
    screenshot(hwnd, out2)
    print("SAVED", out2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


