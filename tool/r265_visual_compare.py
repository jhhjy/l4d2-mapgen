# -*- coding: utf-8 -*-
"""R265：屋顶空调抬升前后同机位对照。

流程：临时安装改前 BSP/NAV -> 启动游戏 -> 按键前读 console -> F8 固定机位
-> 截图；关闭游戏 -> 恢复改后 BSP/NAV -> 同机位再截图 -> 关闭游戏。
仅用于视觉对照，正式文件最终恢复为 R265 版本。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "skyscraper_c2"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r265_visual_compare.cfg"
NEW_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
NEW_NAV = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
OLD_BSP = Path(r"D:\L4D2_Work\r265_skyscraper_c2_ac_20261202-032825\maps__campaign__skyscraper_c2.bsp")
OLD_NAV = Path(r"D:\L4D2_Work\r265_skyscraper_c2_ac_20261202-032825\maps__campaign__skyscraper_c2.nav")
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
OUT_BEFORE = ROOT / "reports" / "r265_ac_before.png"
OUT_AFTER = ROOT / "reports" / "r265_ac_after.png"
OUT_DIFF = ROOT / "reports" / "r265_ac_diff.png"
OUT_LOG = ROOT / "reports" / "r265_visual_compare.log"
OUT_JSON = ROOT / "reports" / "r265_visual_compare.json"
BAD = (
    "FATAL ERROR", "Engine Error", "Executable crashed",
    "Unable to load", "Failed to load", "not precached",
    "missing stringtable dictionary", "Material not found",
)


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def find_window() -> int:
    """先找精确 D3D9 标题，再退回所有含 Left 4 Dead 2 的顶层窗口。"""
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """切前台并核对。"""
    user32 = ctypes.windll.user32
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    return user32.GetForegroundWindow() == hwnd


def tap(vk: int) -> None:
    """单键。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def no_heavy() -> None:
    """确保无并发游戏/编译进程。"""
    names = {
        line.split()[0].lower()
        for line in subprocess.run(["tasklist"], capture_output=True, text=True,
                                   encoding="utf-8", errors="ignore").stdout.splitlines()
        if line.strip()
    }
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行")


def run_once(bsp: Path, nav: Path, png: Path, label: str) -> dict:
    """安装指定 BSP/NAV，载入并固定机位截图。"""
    no_heavy()
    # 直接复制指定版本，避免 installer 固定指向 R265。
    import shutil
    shutil.copy2(bsp, GAME_BSP)
    shutil.copy2(nav, GAME_NAV)
    CFG.write_text(
        "// R265 AC before/after same camera\n"
        "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
        'bind F8 "setpos -3117 -320 430;setang 0 90 0;echo R265_AC_CAM"\n',
        encoding="utf-8",
    )
    CONSOLE.unlink(missing_ok=True)
    proc = subprocess.Popen([
        str(GAME / "left4dead2.exe"), "-game", "left4dead2",
        "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
        "-condebug", "-nopause", "-nocef", "-nogameoverlay",
        "+exec", CFG.name, "+map", MAP, "coop",
    ], cwd=str(GAME))
    try:
        text = ""
        for _ in range(240):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    break
        else:
            raise RuntimeError(f"{label} 地图未载入")
        hwnd = 0
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        for _ in range(240):
            hwnd = cap.find_window()
            if hwnd:
                break
            time.sleep(0.5)
        if not hwnd or not cap.focus(hwnd):
            raise RuntimeError(f"{label} 未找到/未切前台游戏窗口")
        time.sleep(8.0)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        if bad:
            raise RuntimeError(f"{label} 按键前 console 有致命报错: {bad}")
        cap.screenshot(hwnd, png)
        tap(0x77)  # F8 固定机位
        time.sleep(3.5)
        size = cap.screenshot(hwnd, png)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        bad_after = [p for p in BAD if p in text]
        return {
            "label": label,
            "bsp_bytes": bsp.stat().st_size,
            "bsp_sha256": sha(bsp),
            "nav_bytes": nav.stat().st_size,
            "nav_sha256": sha(nav),
            "png": str(png),
            "size": list(size),
            "bytes": png.stat().st_size,
            "sha256": sha(png),
            "console_bad_before_key": bad,
            "console_bad_after": bad_after,
            "console_bytes": len(text.encode("utf-8", errors="ignore")),
        }
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)


def main() -> int:
    """执行前后对照，并在 finally 恢复 R265 正式文件。"""
    try:
        before = run_once(OLD_BSP, OLD_NAV, OUT_BEFORE, "before")
        after = run_once(NEW_BSP, NEW_NAV, OUT_AFTER, "after")
        # 计算同机位差异，保存可见差异图。
        a = Image.open(OUT_BEFORE).convert("RGB")
        b = Image.open(OUT_AFTER).convert("RGB")
        if a.size != b.size:
            raise RuntimeError(f"图像尺寸不一致: {a.size} vs {b.size}")
        diff = ImageChops.difference(a, b)
        bbox = diff.getbbox()
        diff.save(OUT_DIFF)
        result = {
            "round": "R265",
            "map": MAP,
            "camera": "setpos -3117 -320 430; setang 0 90 0",
            "before": before,
            "after": after,
            "diff_bbox": list(bbox) if bbox else None,
            "diff_bytes": OUT_DIFF.stat().st_size,
            "diff_sha256": sha(OUT_DIFF),
            "visible_effect": bbox is not None,
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not before["console_bad_after"] and not after["console_bad_after"] else 1
    finally:
        # 无论成功/失败，最终都恢复 R265 正式 BSP/NAV。
        import shutil
        shutil.copy2(NEW_BSP, GAME_BSP)
        shutil.copy2(NEW_NAV, GAME_NAV)


if __name__ == "__main__":
    raise SystemExit(main())
