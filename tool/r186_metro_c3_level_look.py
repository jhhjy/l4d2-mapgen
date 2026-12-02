# -*- coding: utf-8 -*-
"""R186：metro_c3 平视补拍，专门验收 R185 西墙长椅是否真的渲染。

思路：
1. 复用 r144 的启动与 PrintWindow 截图，只截游戏窗口；
2. 先读 console.log 确认出现 `Map: metro_c3` 且无载入错误；
3. 用相对鼠标事件把默认 49 度俯角抬到约 10~15 度平视；
4. 连拍两张，HUD 自带 cl_showpos，可直接核对角度。
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
MAP = os.environ.get("R186_MAP", "metro_c3")
# 负数 dy 表示鼠标向上，Source 里会把 pitch 往负数方向压，即抬视角。
PITCH_COUNTS = int(os.environ.get("R186_PITCH", "-1700"))
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def main() -> int:
    """启动、等图、把视角抬平、截图；失败时保留明确退出码。"""
    # 先把 r144 模块里的 MAP 改成当前地图，wait_map 才能匹配 console 行。
    cap.MAP = MAP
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
        if not cap.wait_map():
            print("MAP_LINE_WAIT_FAIL")
            return 4
        time.sleep(10.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = [p for p in BAD if p in text]
        print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 5
        # 确认 console 干净后才把窗口切前台并动鼠标。
        cap.focus(hwnd)
        time.sleep(0.5)
        cap.screenshot(hwnd, REPORTS / "r186_bench_before.png")
        # 抬视角到接近水平，保留一点下倾以便同时看到地面和长椅。
        cap.move_mouse(0, PITCH_COUNTS)
        time.sleep(1.2)
        cap.screenshot(hwnd, REPORTS / "r186_bench_level.png")
        # 再补一点上抬，防止长椅顶部仍在画面上沿之外。
        cap.move_mouse(0, -500)
        time.sleep(1.2)
        cap.screenshot(hwnd, REPORTS / "r186_bench_level2.png")
        print("SAVED", REPORTS / "r186_bench_before.png")
        print("SAVED", REPORTS / "r186_bench_level.png")
        print("SAVED", REPORTS / "r186_bench_level2.png")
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
