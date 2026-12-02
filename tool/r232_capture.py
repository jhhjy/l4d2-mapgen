# -*- coding: utf-8 -*-
"""R232：对运行中的 island_c2 切固定机位并 PrintWindow 抓图（先读 console）。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
import r133_setscene as ss  # noqa: E402
from r126_capture import find_window, focus, screenshot  # noqa: E402

LOG = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\console.log")
POS = "-2200.00 -1980.00 1290.00"
ANG = "-16 124 0"


def main() -> int:
    """先读 console，再切机位抓图。argv[1] 为输出路径。"""
    out = Path(sys.argv[1])
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = [p for p in ("Host_Error", "Engine Error", "CMapLoaderHelper", "missing stringtable dictionary",
                       "not precached", "MapEntity_ParseAllEntities", "found entity when expecting") if p in text]
    print(f"CONSOLE_BYTES={LOG.stat().st_size if LOG.exists() else 0} BAD={bad}")
    if bad:
        return 4
    hwnd = find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    time.sleep(0.3)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(0.8)
    for cmd in ("sv_cheats 1", "cl_showpos 1", f"setpos {POS}", f"setang {ANG}"):
        ss.type_text(cmd)
        ss.tap(ss.VK_RETURN, 0x1C)
        time.sleep(0.45)
    ss.tap(ss.VK_OEM_3, 0x29)
    time.sleep(1.6)
    size = screenshot(hwnd, out)
    print(f"SAVED {out} {size[0]}x{size[1]} pos={POS} ang={ANG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
