# -*- coding: utf-8 -*-
"""R232 诊断：用正确语法 ent_create 生成轮胎，并连拍多张避开天气压暗。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r133_setscene as ss  # noqa: E402
from r126_capture import find_window, focus, screenshot  # noqa: E402


def main() -> int:
    """生成并对同一位置连拍。"""
    hw = find_window()
    if not hw:
        print("NO_GAME_WINDOW")
        return 2
    focus(hw)
    time.sleep(0.3)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in ("sv_cheats 1", "noclip", "setpos -2313.00 -1841.20 1400.00", "setang -89 0 0",
                "ent_create prop_dynamic model models/props_urban/tire001.mdl"):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.5)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.5)
    for i in range(6):
        time.sleep(2.5)
        path = ROOT / "reports" / f"r232_diag_{i}.png"
        screenshot(hw, path)
        print(i, path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
