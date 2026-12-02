# -*- coding: utf-8 -*-
"""R258：在候选 NAV 上选中 area 283，导出 nav_save_selected 的 KeyValues 格式。

只使用探针 BSP/NAV；不写正式 skyscraper_c2。
"""
from __future__ import annotations

import ctypes
import json
import shutil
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
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r258_export.cfg"
CONSOLE = L4D / "console.log"
OUT = ROOT / "reports" / "r258_ground_export_audit.json"
OUT_LOG = ROOT / "reports" / "r258_ground_export_console.log"
KV_NAME = "r258_ground.kv"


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
    """启动探针，导出 area 283。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r258_export_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    try:
        task = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in task.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        if not BSP.exists() or not NAV.exists():
            raise RuntimeError("缺少探针 BSP 或候选 NAV")
        shutil.copy2(BSP, backup / "probe_bsp")
        shutil.copy2(NAV, backup / "probe_nav")
        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NAV, GAME_NAV)
        CFG.write_text(
            "// R258 export nav area 283\n"
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
            'bind F12 "sv_cheats 1;nav_edit 1;echo R258_NAV_EDIT_ON"\n'
            'bind F11 "nav_clear_selected_set;nav_select_radius 999999;nav_save_selected r258_ground.kv;echo R258_EXPORT_DONE"\n',
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        # 清掉可能的旧导出文件。
        for p in [GAME / KV_NAME, L4D / KV_NAME, L4D / "maps" / KV_NAME]:
            p.unlink(missing_ok=True)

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
            raise RuntimeError("探针图未启动")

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
        tap(0x7A)  # F11 选择并导出
        for _ in range(40):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R258_EXPORT_DONE" in text:
                break
        time.sleep(1.5)

        shutil.copy2(CONSOLE, OUT_LOG)
        kvs = [p for p in [GAME / KV_NAME, L4D / KV_NAME, L4D / "maps" / KV_NAME] if p.exists()]
        for p in kvs:
            shutil.copy2(p, backup / p.name)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        for p in [GAME / KV_NAME, L4D / KV_NAME, L4D / "maps" / KV_NAME]:
            p.unlink(missing_ok=True)

        lines = [line for line in OUT_LOG.read_text(encoding="utf-8", errors="ignore").splitlines() if "R258" in line or "nav" in line.lower()]
        result = {
            "round": "R258-export",
            "map": MAP,
            "kv_found": [str(x) for x in kvs],
            "kv_bytes": [(backup / x.name).stat().st_size for x in kvs],
            "kv_text": (backup / kvs[0].name).read_text(encoding="utf-8", errors="ignore")[:3000] if kvs else "",
            "key_lines": lines[-20:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_NAV.exists() and not GAME_BSP.exists(),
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
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e)


if __name__ == "__main__":
    raise SystemExit(main())

