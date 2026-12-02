# R180：通用进图冒烟：只看能否加载、console 是否干净，不改地图逻辑
from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = os.environ.get("R180_MAP", "maze_route_test")
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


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
         "-h", "720", "-nogameoverlay", "+cl_showpos", "1", "+map", MAP]
        + os.environ.get("R180_EXTRA", "").split(),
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
        # 默认只等 8 秒看载入；排查运行时崩溃时可用 R180_HOLD 拉长，确认过了物理/导演首轮 tick。
        time.sleep(float(os.environ.get("R180_HOLD", "8")))
        if proc.poll() is not None:
            print(f"RUNTIME_EXIT={proc.returncode}")
            return 5
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"MAP={MAP} CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        cap.screenshot(hwnd, REPORTS / f"r180_smoke_{MAP}.png")
        # 可选：按鼠标计数抬视角，补拍默认 49 度俯角看不到的低位/贴墙物件。
        pitch = int(os.environ.get("R180_PITCH", "0"))
        if pitch:
            cap.focus(hwnd)
            time.sleep(0.4)
            cap.move_mouse(0, pitch)
            time.sleep(1.2)
            cap.screenshot(hwnd, REPORTS / f"r180_smoke_{MAP}_level.png")
            print("SAVED_LEVEL", REPORTS / f"r180_smoke_{MAP}_level.png")
        shutil.copyfile(cap.LOG, REPORTS / f"r180_smoke_{MAP}.log")
        return 0 if not bad else 6
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
