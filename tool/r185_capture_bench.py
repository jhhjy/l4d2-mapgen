"""R185：用 r180 的稳定启动参数进 metro_c3，再把视角上抬后截图，取证西墙长椅。"""
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = "metro_c3"
OUT = REPORTS / "r185_metro_c3_bench_up.png"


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
         "-h", "720", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP],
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
        if not hwnd:
            print("NO_GAME_WINDOW")
            return 2
        cap.wait_map()
        time.sleep(16.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = cap.console_errors(text)
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 4
        # 聚焦并把视角从默认 49° 俯角抬到接近水平；r144 已用同一组参数校准过。
        cap.focus(hwnd)
        rect = cap.wintypes.RECT()
        cap.user32.GetWindowRect(hwnd, cap.ctypes.byref(rect))
        cap.user32.SetCursorPos((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
        for _ in range(3):
            cap.move_mouse(0, -110)
        time.sleep(0.8)
        size = cap.screenshot(hwnd, OUT)
        shutil.copyfile(cap.LOG, REPORTS / "r185_metro_c3_bench_up.log")
        print(f"SAVED {OUT} {size[0]}x{size[1]}")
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
