# -*- coding: utf-8 -*-
"""R175：进 metro_c1，关进程前拷出 console.log 并补一张默认机位。

L4D2 的 -condebug 日志在进程退出时会被引擎删除，所以必须在关闭前复制。
"""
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
    """关闭游戏进程。"""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    """启动、读日志、截图、拷日志。"""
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
        cap.focus(hwnd)
        time.sleep(1.0)
        cap.screenshot(hwnd, REPORTS / "r175_metro_c1_bin_default.png")
        # 关键：关闭前拷日志，之后引擎会删掉源文件。
        shutil.copyfile(cap.LOG, REPORTS / "r175_console_final.log")
        print(f"CONSOLE_COPIED={REPORTS / 'r175_console_final.log'}")
        return 0 if not bad else 6
    finally:
        close(proc)


if __name__ == "__main__":
    raise SystemExit(main())
