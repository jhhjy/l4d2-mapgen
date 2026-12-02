# -*- coding: utf-8 -*-
"""R258：候选 NAV 上执行 nav_merge_mesh 导入手工台面 NAV 面，并查询。

只写游戏 maps 下的临时 BSP/NAV/KV；不写正式 skyscraper_c2。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import struct
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r257_bot_probe"
BSP = Path(r"D:\L4D2_Work\r257_temp_archive_20261201-185546\_r257_bot_probe.bsp")
NAV = ROOT / "reports" / "r257_probe_nav.nav"
KV = ROOT / "reports" / "r258_manual_nav_4areas.txt"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
GAME_KV = L4D / "maps" / "r258_manual_4areas.txt"
CFG = L4D / "cfg" / "r258_manual_nav.cfg"
CONSOLE = L4D / "console.log"
NUT_SRC = ROOT / "tool" / "r258_manual_nav_query.nut"
NUT = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
OUT = ROOT / "reports" / "r258_manual_nav_4areas_audit.json"
OUT_LOG = ROOT / "reports" / "r258_manual_nav_4areas_console.log"


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """找游戏窗口。"""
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
    """导入并查询。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r258_manual_nav_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    try:
        task = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in task.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        for p in (BSP, NAV, KV):
            if not p.exists():
                raise RuntimeError(f"缺少 {p}")
        shutil.copy2(BSP, backup / "probe_bsp")
        shutil.copy2(NAV, backup / "probe_nav")
        shutil.copy2(KV, backup / "manual_nav.txt")
        shutil.copy2(BSP, GAME_BSP)
        # 候选 NAV 的 header BSP size 已与探针 BSP 一致，直接复制。
        shutil.copy2(NAV, GAME_NAV)
        shutil.copy2(KV, GAME_KV)
        shutil.copy2(NUT_SRC, NUT)
        CFG.write_text(
            "// R258 nav_merge_mesh manual areas\n"
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
            'bind F12 "sv_cheats 1;nav_edit 1;echo R258_EDIT_ON"\n'
            'bind F11 "nav_clear_selected_set;nav_merge_mesh r258_manual_4areas;echo R258_MERGE_DONE;nav_save;echo R258_SAVE_DONE"\n',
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
                if f"Map: {MAP}" in text and "R258_THINK_START" in text:
                    break
        else:
            raise RuntimeError("探针图/查询脚本未启动")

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
        tap(0x7B)  # F12 开启 nav_edit
        time.sleep(2.0)
        tap(0x7A)  # F11 导入 + nav_save

        merge_done = False
        save_done = False
        query_done = False
        for _ in range(120):  # 最多 60 秒
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            merge_done = "R258_MERGE_DONE" in text
            save_done = "R258_SAVE_DONE" in text
            query_done = "R258_DONE" in text
            if merge_done and save_done and query_done:
                break

        shutil.copy2(CONSOLE, OUT_LOG)
        if GAME_NAV.exists():
            shutil.copy2(GAME_NAV, backup / "after_merge.nav")
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        GAME_KV.unlink(missing_ok=True)
        NUT.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        lines = [line for line in text.splitlines() if line.startswith(("R258_", "Map:"))]
        result = {
            "round": "R258-manual-nav",
            "map": MAP,
            "merge_done": merge_done,
            "save_done": save_done,
            "query_done": query_done,
            "after_merge_nav_bytes": (backup / "after_merge.nav").stat().st_size if (backup / "after_merge.nav").exists() else 0,
            "after_merge_nav_sha256": sha(backup / "after_merge.nav"),
            "query_lines": lines[-40:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_NAV.exists() and not GAME_BSP.exists() and not GAME_KV.exists(),
            "backup_dir": str(backup),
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
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                GAME_KV.unlink(missing_ok=True)
                NUT.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e)


if __name__ == "__main__":
    raise SystemExit(main())


