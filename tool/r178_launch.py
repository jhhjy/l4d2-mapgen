# R178：进 maze_alone，读 console 无报错后拍默认机位与右转机位
from __future__ import annotations

import ctypes
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def close(proc):
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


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
         "-h", "720", "+cl_showpos", "1", "+map", "maze_alone"],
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
            shutil.copyfile(cap.LOG, REPORTS / "r178_console_bad.log")
            return 6

        ctypes.windll.user32.SetCursorPos(640, 360)
        time.sleep(0.3)
        cap.focus(hwnd)
        time.sleep(1.0)
        cap.screenshot(hwnd, REPORTS / "r178_maze_alone_bucket_default.png")
        print("SHOT default")

        # 默认机位俯角约 56°，抬头 300 像素到接近平视，再右转到水桶方向。
        cap.move_mouse(0, -300)
        time.sleep(1.2)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r178_maze_alone_bucket_up.png")
        print("SHOT up")

        cap.move_mouse(120, 0)
        time.sleep(1.2)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r178_maze_alone_bucket_right.png")
        print("SHOT right")

        shutil.copyfile(cap.LOG, REPORTS / "r178_console_final.log")
        print(f"CONSOLE_COPIED={REPORTS / 'r178_console_final.log'}")
        return 0
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())
