# -*- coding: utf-8 -*-
"""R230：从出生间北侧回看，拍吸顶灯与长椅/垃圾桶的空间关系。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r133_setscene as ss  # noqa: E402
from r126_capture import screenshot  # noqa: E402

LOG = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r230_metro_spawn_lamp_context.png")


def main() -> int:
    """先读 console，再切机位并抓图。"""
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = [p for p in ("Host_Error", "Engine Error", "CMapLoaderHelper", "missing stringtable dictionary") if p in text]
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        return 4
    hwnd = ss.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    ss.focus(hwnd)
    time.sleep(0.3)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in (
        "sv_cheats 1",
        "setpos -2444.37 4150.00 -700.00",
        "setang -44 270 0",
    ):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.5)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.4)
    size = screenshot(hwnd, OUT)
    print(f"SAVED {OUT} {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
