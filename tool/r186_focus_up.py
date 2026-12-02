# -*- coding: utf-8 -*-
"""R186 辅助：等 skyscraper_c2 真正载入后，把游戏窗口聚焦并向上抬视角。

由 r180_smoke.py 后台启动游戏，本脚本只做载入后的鼠标动作；截图仍由 r180 在
HOLD 结束时统一完成，避免在冷启动阶段发输入。
"""
from __future__ import annotations

import os
import time

import r144_launch_capture as cap

MAP = os.environ.get("R186_MAP", "skyscraper_c2")
PITCH = int(os.environ.get("R186_PITCH", "-1500"))


def main() -> int:
    """轮询窗口和 console 的 Map 行，载入成功后才发鼠标事件。"""
    cap.MAP = MAP
    hwnd = 0
    for _ in range(120):
        hwnd = cap.find_window()
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        if hwnd and f"Map: {MAP}" in text:
            break
        time.sleep(0.5)
    else:
        print("WAIT_MAP_TIMEOUT")
        return 3
    # 等地图实体和首帧稳定，避免把输入打到载入画面。
    time.sleep(2.0)
    cap.focus(hwnd)
    time.sleep(0.5)
    cap.move_mouse(0, PITCH)
    print(f"FOCUSED={hwnd} PITCH={PITCH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
