# -*- coding: utf-8 -*-
"""R265：用相机探针 BSP 拍改前/改后同机位对照。

探针只复制 BSP 并注入 logic_script(r265_cam)，由 VScript 固定
主机在 AC 正前方；不按键、不切菜单、只截游戏窗口。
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

from PIL import Image, ImageChops

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_r265_cam_probe"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
FORMAL_NAV = ROOT / "maps" / "campaign" / "skyscraper_c2.nav"
GAME_FORMAL_BSP = L4D / "maps" / "skyscraper_c2.bsp"
GAME_FORMAL_NAV = L4D / "maps" / "skyscraper_c2.nav"
BEFORE_BSP = ROOT / "maps" / "_r265_cam_before.bsp"
BEFORE_NAV = ROOT / "maps" / "_r265_cam_before.nav"
AFTER_BSP = ROOT / "maps" / "_r265_cam_after.bsp"
AFTER_NAV = ROOT / "maps" / "_r265_cam_after.nav"
OUT_BEFORE = ROOT / "reports" / "r265_cam_before.png"
OUT_AFTER = ROOT / "reports" / "r265_cam_after.png"
OUT_DIFF = ROOT / "reports" / "r265_cam_diff.png"
OUT_JSON = ROOT / "reports" / "r265_cam_visual.json"
CONSOLE = L4D / "console.log"
BAD = (
    "FATAL ERROR", "Engine Error", "Executable crashed",
    "Unable to load", "Failed to load", "not precached",
    "missing stringtable dictionary", "Material not found",
)


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def no_heavy() -> None:
    """禁止并发游戏/编译。"""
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
    """安装探针，载入，等待 VScript 固定机位，截图。"""
    no_heavy()
    shutil.copy2(bsp, GAME_BSP)
    shutil.copy2(nav, GAME_NAV)
    CONSOLE.unlink(missing_ok=True)
    proc = subprocess.Popen([
        str(GAME / "left4dead2.exe"), "-game", "left4dead2",
        "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
        "-condebug", "-nopause", "-nocef", "-nogameoverlay",
        "+map", PROBE_MAP, "coop",
    ], cwd=str(GAME))
    try:
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {PROBE_MAP}" in text and "R265_CAM_PLACED" in text:
                    break
        else:
            raise RuntimeError(f"{label} 探针未载入/相机未固定")
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        hwnd = 0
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
            raise RuntimeError(f"{label} console 有致命报错: {bad}")
        size = cap.screenshot(hwnd, png)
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
            "console_bad": bad,
            "console_bytes": len(text.encode("utf-8", errors="ignore")),
            "cam_placed": "R265_CAM_PLACED" in text,
        }
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)


def main() -> int:
    """执行 before/after，并在 finally 恢复正式 BSP/NAV。"""
    try:
        before = run_once(BEFORE_BSP, BEFORE_NAV, OUT_BEFORE, "before")
        after = run_once(AFTER_BSP, AFTER_NAV, OUT_AFTER, "after")
        a = Image.open(OUT_BEFORE).convert("RGB")
        b = Image.open(OUT_AFTER).convert("RGB")
        if a.size != b.size:
            raise RuntimeError(f"尺寸不一致: {a.size} vs {b.size}")
        diff = ImageChops.difference(a, b)
        bbox = diff.getbbox()
        diff.save(OUT_DIFF)
        result = {
            "round": "R265",
            "map": "skyscraper_c2",
            "probe_map": PROBE_MAP,
            "camera": "VScript setpos -3117 -320 430; SetAngles(10,90,0)",
            "before": before,
            "after": after,
            "diff_bbox": list(bbox) if bbox else None,
            "diff_bytes": OUT_DIFF.stat().st_size,
            "diff_sha256": sha(OUT_DIFF),
            "visible_effect": bbox is not None,
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        shutil.copy2(FORMAL_BSP, GAME_FORMAL_BSP)
        shutil.copy2(FORMAL_NAV, GAME_FORMAL_NAV)


if __name__ == "__main__":
    raise SystemExit(main())
