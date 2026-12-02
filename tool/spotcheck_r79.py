# -*- coding: utf-8 -*-
"""第79轮：五主题实机抽检（阴影 + 曝光）。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_EXE = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe")
CAPTURE = ROOT / "tool" / "capture-game.ps1"
OUT = ROOT / "reports" / "walk_run"
OUT.mkdir(parents=True, exist_ok=True)

MAPS = [
    ("skyscraper_c1", "城市"),
    ("metro_c1", "地铁"),
    ("maze_alone", "迷宫"),
    ("island_c1", "海岛"),
    ("wheat_c2", "麦田"),
]


def wait_window(timeout=35):
    deadline = time.time() + timeout
    while time.time() < deadline:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-Process left4dead2 -ErrorAction SilentlyContinue | "
             "Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"],
            capture_output=True, text=True,
        )
        if p.stdout.strip():
            return True
        time.sleep(2)
    return False


def main():
    results = []
    for map_name, theme in MAPS:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"],
            capture_output=True,
        )
        time.sleep(2)
        subprocess.Popen(
            [str(GAME_EXE), "-game", "left4dead2", "-novid",
             "-windowed", "-noborder", "-w", "1280", "-h", "720",
             "+map", map_name],
            cwd=str(GAME_EXE.parent),
        )
        if not wait_window():
            results.append({"map": map_name, "theme": theme, "status": "window_timeout"})
            print(f"{map_name}: window_timeout", flush=True)
            continue
        time.sleep(55)
        p = subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(CAPTURE), "-Once"],
            capture_output=True, text=True, encoding="utf-8", errors="ignore",
        )
        shot_line = next(
            (line for line in p.stdout.splitlines() if line.startswith("SHOT:")),
            None,
        )
        if not shot_line:
            results.append({
                "map": map_name, "theme": theme, "status": "capture_failed",
                "output": (p.stdout + p.stderr)[-800:],
            })
            print(f"{map_name}: capture_failed", flush=True)
            continue
        src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", shot_line).group(1))
        dst = OUT / f"r79_{map_name}.png"
        shutil.move(str(src), str(dst))
        bright = re.search(r"bright=([0-9.]+)", shot_line)
        results.append({
            "map": map_name, "theme": theme, "status": "ok",
            "shot": str(dst.relative_to(ROOT)),
            "bright": float(bright.group(1)) if bright else None,
        })
        print(f"{map_name}: OK {dst.name} bright={bright.group(1) if bright else '?'}", flush=True)
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"],
            capture_output=True,
        )
        time.sleep(2)

    out = {
        "round": 79,
        "maps": results,
        "ok": sum(1 for r in results if r["status"] == "ok"),
        "failed": sum(1 for r in results if r["status"] != "ok"),
    }
    path = ROOT / "reports" / "compile_test" / "r79_spotcheck.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {path.relative_to(ROOT)} ok={out['ok']} failed={out['failed']}", flush=True)


if __name__ == "__main__":
    main()
