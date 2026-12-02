# -*- coding: utf-8 -*-
"""R232 勘察二：从沙地东侧向西看救生圈候选点，确认背景是否有海。"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402
import r133_setscene as ss  # noqa: E402
from r126_capture import screenshot  # noqa: E402

MAP = "island_c2"
cap.MAP = MAP
OUT1 = ROOT / "reports" / "r232_recon_site_a.png"
OUT2 = ROOT / "reports" / "r232_recon_site_b.png"


def main() -> int:
    """启动、审计、两个机位。"""
    if cap.LOG.exists():
        cap.LOG.unlink()
    # 上一轮勘察留下的游戏进程会让新 console.log 收不到载入行；先统一清掉再启动。
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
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
    time.sleep(20.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad = cap.console_errors(text)
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size if cap.LOG.exists() else 0} BAD={bad}")
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4

    def shot(pos: str, ang: str, out: Path) -> None:
        """切机位并抓图。"""
        cap.focus(hwnd)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(0.7)
        for cmd in ("sv_cheats 1", f"setpos {pos}", f"setang {ang}"):
            ss.type_text(cmd)
            ss.tap(ss.VK_RETURN, 0x1C)
            time.sleep(0.45)
        ss.tap(ss.VK_OEM_3, 0x29)
        time.sleep(1.6)
        print("SHOT", out.name, screenshot(hwnd, out))

    shot("-2080.00 -1880.00 1340.00", "-8 180 0", OUT1)
    shot("-2350.00 -1690.00 1345.00", "-10 -165 0", OUT2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
