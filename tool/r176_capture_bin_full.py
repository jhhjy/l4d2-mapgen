# -*- coding: utf-8 -*-
"""R176：抬头拍全 metro_c1 新垃圾桶，并在关进程前拷 console.log。

默认机位俯角约 49°，桶顶会被切出画面；这里先把光标归中，再向上抬视约 20°。
"""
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


def center_cursor(hwnd):
    """把光标压到客户区中心，避免焦点偏移带来大幅视角漂移。"""
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = ctypes.wintypes.POINT(rect.right // 2, rect.bottom // 2)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
    ctypes.windll.user32.SetCursorPos(pt.x, pt.y)


def close(proc):
    """关闭游戏进程。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """启动、抬头、截图、拷日志。"""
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
         "-h", "720", "+cl_showpos", "1", "+map", "metro_c1"],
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
        time.sleep(12.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        center_cursor(hwnd)
        time.sleep(0.3)
        cap.focus(hwnd)
        time.sleep(1.2)
        # 向上抬视 180 计数，约 20°，让桶顶口进入画面。
        cap.move_mouse(0, -180)
        time.sleep(0.6)
        cap.focus(hwnd)
        cap.screenshot(hwnd, REPORTS / "r176_metro_c1_bin_full.png")
        shutil.copyfile(cap.LOG, REPORTS / "r176_console_final.log")
        print("SHOT r176_metro_c1_bin_full.png")
        print(f"CONSOLE_COPIED={REPORTS / 'r176_console_final.log'}")
        return 0 if not bad else 6
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())

