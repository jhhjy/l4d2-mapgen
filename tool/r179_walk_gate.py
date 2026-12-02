# R179：进图读 console 无错后，按住 W 顶到第一道错位闸，拍近景与持续顶撞证据
from __future__ import annotations

import ctypes
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = "maze_route_test"
KEYEVENTF_KEYUP = 0x0002
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def hold_w(seconds: float) -> None:
    """按住 W 前进，模拟玩家直冲闸门。"""
    cap.user32.keybd_event(0x57, 0x11, 0, 0)
    time.sleep(seconds)
    cap.user32.keybd_event(0x57, 0x11, KEYEVENTF_KEYUP, 0)
    time.sleep(0.6)


def main() -> int:
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    else:
        print("EXISTING_GAME_WINDOW")
        return 2
    if cap.LOG.exists():
        cap.LOG.unlink()
    proc = subprocess.Popen(
        [str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280",
         "-h", "720", "+cl_showpos", "1", "+map", MAP],
        cwd=str(cap.GAME_DIR),
    )
    try:
        hwnd = 0
        for _ in range(120):
            hwnd = cap.find_window()
            if hwnd:
                break
            if proc.poll() is not None:
                print(f"GAME_EXITED_EARLY={proc.returncode}")
                return 3
            time.sleep(0.6)
        cap.wait_map()
        time.sleep(35.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            shutil.copyfile(cap.LOG, REPORTS / "r179_walk_console_bad.log")
            return 6

        ctypes.windll.user32.SetCursorPos(640, 360)
        cap.focus(hwnd)
        time.sleep(1.0)
        # 抬头到平视，便于看闸体；不横向转头，保持正面直冲。
        cap.move_mouse(0, -300)
        time.sleep(0.5)
        hold_w(6.0)
        cap.screenshot(hwnd, REPORTS / "r179_gate_close.png")
        print("SHOT gate_close")

        # 再顶 2.2 秒：如果被实体挡住，位置不应继续明显前移。
        hold_w(2.2)
        cap.screenshot(hwnd, REPORTS / "r179_gate_block.png")
        print("SHOT gate_block")

        shutil.copyfile(cap.LOG, REPORTS / "r179_walk_console.log")
        return 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
