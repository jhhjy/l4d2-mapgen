# -*- coding: utf-8 -*-
"""R251：skyscraper_c2 屋顶检修台同机位取证（before/after），单实例 1280×720。

相机由 r251_make_camera.py 注入；截图后恢复正式 BSP/NAV 并删除临时脚本。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r251_skyscraper_c2_roofdeck_20261201-131044")
MAP = "skyscraper_c2"
cap.MAP = MAP
KEEP = {
    "before": (BACKUP / "game_skyscraper_c2_post.bsp", BACKUP / "game_skyscraper_c2_post.nav"),
    "after": (BACKUP / "game_skyscraper_c2_post.bsp", BACKUP / "game_skyscraper_c2_post.nav"),
}


def main() -> int:
    """启动游戏，等待相机打印坐标后截图并恢复正式文件。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", choices=["before", "after"])
    args = ap.parse_args()
    tag = args.tag
    out = ROOT / "reports" / f"r251_skyscraper_c2_deck_{tag}.png"
    console = ROOT / "reports" / f"r251_skyscraper_c2_camera_console_{tag}.log"
    audit_path = ROOT / "reports" / f"r251_skyscraper_c2_camera_capture_{tag}.json"

    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if cap.LOG.exists():
        cap.LOG.unlink()
    proc = subprocess.Popen([
        str(cap.EXE), "-novid", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "-noborder", "-nopause", "-nocef", "-nogameoverlay",
        "+cl_showpos", "1", "+sv_cheats", "1", "+r_drawviewmodel", "0", "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    try:
        for _ in range(150):
            hwnd = cap.find_window()
            if hwnd:
                break
            time.sleep(0.6)
        if not hwnd:
            print("NO_GAME_WINDOW")
            return 2
        if not cap.wait_map():
            print("MAP_LINE_WAIT_FAIL")
            return 3
        ready = False
        for _ in range(100):
            if cap.LOG.exists():
                t = cap.LOG.read_text(encoding="utf-8", errors="ignore")
                if "R251_CAM_POS" in t:
                    ready = True
                    break
            time.sleep(0.5)
        if not ready:
            print("CAMERA_POS_NOT_PRINTED")
            return 6
        # 等场景稳定，避免把加载中的黑帧或 HUD 残留当结果。
        time.sleep(10.0)
        text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
        bad = cap.console_errors(text)
        print("BAD", bad, "LOAD", text.count("R251_CAM_SCRIPT_LOAD"),
              "THINK", text.count("R251_CAM_THINK_START"))
        if bad:
            print("CONSOLE_ERROR_ABORT")
            return 4
        if "R251_CAM_SCRIPT_LOAD" not in text:
            print("CAMERA_SCRIPT_NOT_LOADED")
            return 5
        cap.focus(hwnd)
        time.sleep(1.0)
        size = cap.screenshot(hwnd, out)
        shutil.copy2(cap.LOG, console)
        cam_pos = [x for x in text.splitlines() if "R251_CAM_POS" in x][:2]
        cam_ang = [x for x in text.splitlines() if "R251_CAM_ANG" in x][:2]
        audit = {
            "round": "R251",
            "tag": tag,
            "map": MAP,
            "screenshot": str(out),
            "size": list(size),
            "console": str(console),
            "console_bytes": console.stat().st_size if console.exists() else 0,
            "map_lines": text.count(f"Map: {MAP}"),
            "cam_script_load": text.count("R251_CAM_SCRIPT_LOAD"),
            "cam_script_think": text.count("R251_CAM_THINK_START"),
            "cam_pos_line": cam_pos,
            "cam_ang_line": cam_ang,
            "console_bad": bad,
            "fatal": text.count("FATAL ERROR"),
            "dct_warning": text.count("missing stringtable dictionary"),
            "pass": (not bad and text.count(f"Map: {MAP}") == 1
                     and "R251_CAM_SCRIPT_LOAD" in text
                     and "R251_CAM_POS" in text),
        }
        audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return 0 if audit["pass"] else 7
    finally:
        subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
        time.sleep(1.0)
        # 无条件恢复本次 tag 的正式 BSP/NAV，并删除临时相机脚本。
        keep_bsp, keep_nav = KEEP[tag]
        if keep_bsp.exists():
            shutil.copy2(keep_bsp, GAME / "maps" / "skyscraper_c2.bsp")
        if keep_nav.exists():
            shutil.copy2(keep_nav, GAME / "maps" / "skyscraper_c2.nav")
        script = GAME / "scripts" / "vscripts" / "r251_camera.nut"
        if script.exists():
            script.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
