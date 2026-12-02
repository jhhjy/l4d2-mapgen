# -*- coding: utf-8 -*-
"""R266b：正式 maze_c2 smoke + 坡道正面截图（不生成 NAV、不加 BOT）。"""
from __future__ import annotations

import ctypes
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CFG = L4D / "cfg" / "r266_ramp_view.cfg"
CONSOLE = L4D / "console.log"
OUT_PNG = ROOT / "reports" / "R266b_maze_c2_ramp_view.png"
OUT_JSON = ROOT / "reports" / "R266b_maze_c2_ramp_view.json"

sys.path.insert(0, str(ROOT / "tool"))
import r144_launch_capture as cap  # noqa: E402

BAD = (
    "FATAL ERROR", "Engine Error", "Executable crashed",
    "missing stringtable dictionary", "Unable to load", "Failed to load",
    "Material not found", "not precached", "CModelLoader",
)


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def find_window() -> int:
    """找标题含 Left 4 Dead 2 的窗口。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """切前台并核对，失败不盲按键。"""
    user32 = ctypes.windll.user32
    if user32.GetForegroundWindow() == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
    attached = False
    if target_thread and fg_thread and target_thread != fg_thread:
        attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    if attached:
        user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def tap_f5() -> None:
    """发一次 F5，执行 setpos/setang。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x74, 0x3F, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x74, 0x3F, 2, 0)


def main() -> int:
    if subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower().count("left4dead2.exe"):
        raise SystemExit("已有 left4dead2 进程，拒绝双实例")
    if OUT_PNG.exists():
        OUT_PNG.unlink()

    CFG.write_text(
        "// R266b ramp view only\n"
        'bind F5 "echo R266_VIEW_POS;sv_cheats 1;r_drawentities 0;cl_drawhud 0;noclip;setpos 1845 1610 80;setang 10 0 0"\n'
        "r_drawviewmodel 0\n"
        "director_stop\n",
        encoding="utf-8",
    )
    CONSOLE.unlink(missing_ok=True)
    proc = subprocess.Popen(
        [
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+exec", CFG.name, "+map", "maze_c2", "coop",
        ],
        cwd=str(GAME),
    )
    try:
        text = ""
        for _ in range(240):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "Map: maze_c2" in text:
                    break
        else:
            raise RuntimeError("正式地图未载入")

        hwnd = 0
        for _ in range(40):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd or not focus(hwnd):
            raise RuntimeError("窗口未切前台")
        # “Map: maze_c2” 出现时仍在载入画面，必须再等地图实体和相机就绪。
        time.sleep(12.0)
        focus(hwnd)
        tap_f5()
        time.sleep(4.0)
        focus(hwnd)
        size = cap.screenshot(hwnd, OUT_PNG)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
        result = {
            "round": "R266b",
            "map": "maze_c2",
            "smoke": "Map: maze_c2" in text,
            "view_pos": "R266_VIEW_POS" in text,
            "console_bad": [p for p in BAD if p in text],
            "screenshot": {
                "path": str(OUT_PNG),
                "size": list(size),
                "bytes": OUT_PNG.stat().st_size if OUT_PNG.exists() else 0,
                "sha256": sha(OUT_PNG),
            },
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["smoke"] and result["view_pos"] and not result["console_bad"] else 1
    finally:
        if proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        time.sleep(1.0)
        CFG.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
