# R180：固定相机拍摄烧木闸：点火前 / 火中 / 烧穿后，并在任何键控前先读 console
from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = "maze_gatecam"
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
        # 固定相机由 logic_auto 在 1 秒时启用；先等画面稳定再读 console。
        time.sleep(7.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            shutil.copyfile(cap.LOG, REPORTS / "r180_gatecam_console_bad.log")
            return 6
        cap.screenshot(hwnd, REPORTS / "r180_gate_before.png")
        print("SHOT before")
        time.sleep(9.0)   # 阀门在 12 秒自动按下，此时火已烧起来
        cap.screenshot(hwnd, REPORTS / "r180_gate_fire.png")
        print("SHOT fire")
        time.sleep(12.0)  # 10 秒烧穿已结束，闸体应消失
        cap.screenshot(hwnd, REPORTS / "r180_gate_after.png")
        print("SHOT after")
        shutil.copyfile(cap.LOG, REPORTS / "r180_gatecam_console.log")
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
