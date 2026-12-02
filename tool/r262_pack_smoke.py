# -*- coding: utf-8 -*-
"""R262：临时 addon 包载入 smoke（maze_alone）。

严格性：把游戏目录 loose BSP/NAV 临时改名，只让 zzzz_r262_maze_pack_test.vpk
供图；能载入并截图，才证明重建后的 maze_campaign.vpk 内含 R261 钢坡图。
测后无论成败都恢复 loose BSP/NAV、删除临时 addon。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "maze_alone"
PACK = ROOT / "maps" / "maze_campaign.vpk"
ADDON = L4D / "addons" / "zzzz_r262_maze_pack_test.vpk"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r262_pack_smoke.cfg"
OUT_PNG = ROOT / "reports" / "r262_maze_pack_smoke.png"
OUT_LOG = ROOT / "reports" / "r262_maze_pack_smoke.log"
OUT = ROOT / "reports" / "r262_pack_smoke.json"
BAD = (
    "FATAL ERROR", "Engine Error", "Executable crashed", "Unable to load",
    "Failed to load", "not precached", "Map coordinate extents are too large",
)


def sha(p: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """只找标题含 Left 4 Dead 2 的顶层窗口。"""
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
    """把游戏窗口切前台并核对句柄。"""
    u = ctypes.windll.user32
    u.ShowWindow(h, 9)
    u.BringWindowToTop(h)
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    return u.GetForegroundWindow() == h


def main() -> int:
    """执行仅包载入的 smoke，并在 finally 恢复正式文件。"""
    proc = None
    loose_bsp = L4D / "maps" / f"{MAP}.bsp"
    loose_nav = L4D / "maps" / f"{MAP}.nav"
    hidden_bsp = loose_bsp.with_suffix(".bsp.r262hidden")
    hidden_nav = loose_nav.with_suffix(".nav.r262hidden")
    pre_bsp_sha = sha(loose_bsp)
    pre_nav_sha = sha(loose_nav)
    pre_console = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    try:
        out = subprocess.run(
            ["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore"
        ).stdout
        names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行，拒绝启动第二实例")
        if not PACK.exists():
            raise RuntimeError("maze_campaign.vpk 不存在")
        if not loose_bsp.exists() or not loose_nav.exists():
            raise RuntimeError("loose BSP/NAV 不完整，拒绝做包载入测试")
        if hidden_bsp.exists() or hidden_nav.exists():
            raise RuntimeError("发现上次未恢复的 .r262hidden，拒绝继续")

        # 临时移走 loose 图，只留 addon 包供图；测后必须恢复。
        shutil.move(str(loose_bsp), str(hidden_bsp))
        shutil.move(str(loose_nav), str(hidden_nav))
        shutil.copy2(PACK, ADDON)

        CFG.write_text("// R262 pack smoke\nr_drawviewmodel 0\ndirector_stop\n", encoding="utf-8")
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
            raise RuntimeError("仅包载入失败：console 没有 Map: maze_alone")

        hwnd = 0
        for _ in range(60):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        focus(hwnd)
        time.sleep(8.0)
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        size = cap.screenshot(hwnd, OUT_PNG)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        addon_seen = ADDON.name in text or "zzzz_r262_maze_pack_test" in text
        res = {
            "round": "R262-pack-smoke",
            "map": MAP,
            "loaded": f"Map: {MAP}" in text,
            "bad": bad,
            "addon_name": ADDON.name,
            "addon_bytes": ADDON.stat().st_size,
            "addon_sha256": sha(ADDON),
            "pack_bytes": PACK.stat().st_size,
            "pack_sha256": sha(PACK),
            "loose_bsp_hidden_for_test": True,
            "addon_seen_in_console": addon_seen,
            "pre_console_fatal": pre_console.upper().count("FATAL ERROR"),
            "screenshot": str(OUT_PNG),
            "screenshot_size": list(size),
            "screenshot_bytes": OUT_PNG.stat().st_size if OUT_PNG.exists() else 0,
            "screenshot_sha256": sha(OUT_PNG),
        }
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if not bad and res["loaded"] else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        # 先删临时 addon，再恢复 loose 图，避免包和 loose 同时存在。
        ADDON.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        if hidden_bsp.exists():
            if loose_bsp.exists():
                loose_bsp.unlink()
            shutil.move(str(hidden_bsp), str(loose_bsp))
        if hidden_nav.exists():
            if loose_nav.exists():
                loose_nav.unlink()
            shutil.move(str(hidden_nav), str(loose_nav))
        # 恢复后核对哈希必须与测试前一致。
        if sha(loose_bsp) != pre_bsp_sha or sha(loose_nav) != pre_nav_sha:
            raise RuntimeError("loose BSP/NAV 恢复后哈希不一致，请检查备份")
        time.sleep(1.0)


if __name__ == "__main__":
    raise SystemExit(main())
