# -*- coding: utf-8 -*-
"""R258：把 merge 后 NAV 全量导出成 KeyValues，检查新面 ID/包围盒/连接。

只读，不改 NAV。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r257_bot_probe"
BSP = Path(r"D:\L4D2_Work\r257_temp_archive_20261201-185546\_r257_bot_probe.bsp")
NAV = ROOT / "reports" / "r258_connected.nav"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r258_export_after.cfg"
CONSOLE = L4D / "console.log"
SRC_KV = L4D / "maps" / f"{MAP}_selected_0000.txt"
OUT_KV = ROOT / "reports" / "r258_connected_export.txt"
OUT_LOG = ROOT / "reports" / "r258_connected_export_console.log"
OUT = ROOT / "reports" / "r258_connected_export.json"


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """找窗口。"""
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(h: int) -> bool:
    """切前台。"""
    u = ctypes.windll.user32
    if u.GetForegroundWindow() == h:
        return True
    fg = u.GetForegroundWindow()
    t1 = u.GetWindowThreadProcessId(h, None)
    t2 = u.GetWindowThreadProcessId(fg, None)
    at = False
    if t1 and t2 and t1 != t2:
        at = bool(u.AttachThreadInput(t2, t1, True))
    u.ShowWindow(h, 9)
    u.BringWindowToTop(h)
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    if at:
        u.AttachThreadInput(t2, t1, False)
    return u.GetForegroundWindow() == h


def tap(vk: int) -> None:
    """单键。"""
    u = ctypes.windll.user32
    u.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    u.keybd_event(vk, 0x43, 2, 0)


def main() -> int:
    """导出全量 NAV。"""
    proc = None
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        if not BSP.exists() or not NAV.exists():
            raise RuntimeError("缺少 BSP 或 NAV")
        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NAV, GAME_NAV)
        for p in L4D.glob("maps/nav_save_selected_selected_*.txt"):
            p.unlink(missing_ok=True)
        CFG.write_text(
            "// R258 export after merge\n"
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
            'bind F12 "sv_cheats 1;nav_edit 1;echo R258_EDIT_ON"\n'
            'bind F11 "nav_clear_selected_set;nav_select_radius 999999;nav_save_selected;echo R258_EXPORT_DONE"\n',
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    break
        else:
            raise RuntimeError("探针图未载入")

        h = 0
        for _ in range(60):
            h = find_window()
            if h:
                break
            time.sleep(0.3)
        if not h:
            raise RuntimeError("没找到窗口")
        if not focus(h):
            raise RuntimeError("窗口未切前台")
        time.sleep(0.8)
        tap(0x7B)  # F12 开 nav_edit
        time.sleep(2.0)
        tap(0x7A)  # F11 全选并导出

        done = False
        for _ in range(60):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R258_EXPORT_DONE" in text:
                done = True
                break
        shutil.copy2(CONSOLE, OUT_LOG)
        if SRC_KV.exists():
            shutil.copy2(SRC_KV, OUT_KV)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        for p in L4D.glob("maps/nav_save_selected_selected_*.txt"):
            p.unlink(missing_ok=True)

        result = {
            "round": "R258-after-merge-export",
            "done": done,
            "kv_bytes": OUT_KV.stat().st_size if OUT_KV.exists() else 0,
            "kv_sha256": sha(OUT_KV),
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_BSP.exists() and not GAME_NAV.exists(),
        }
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())


