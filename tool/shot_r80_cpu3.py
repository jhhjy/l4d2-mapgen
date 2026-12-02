# -*- coding: utf-8 -*-
"""第80轮：临时用 -cpu_level 3 启动，验证“效果细节中”是否把雨裁掉了。"""
from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_EXE = GAME.parent / "left4dead2.exe"
WORK = ROOT / "reports" / "compile_test" / "r80_cpu3"
MAP = "maze_c2"


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process left4dead2 -ErrorAction SilentlyContinue | Stop-Process -Force"], capture_output=True)
    time.sleep(2)
    subprocess.Popen([
        str(GAME_EXE), "-game", "left4dead2", "-novid", "-windowed", "-noborder",
        "-w", "1280", "-h", "720", "-condebug", "+map", MAP,
    ], cwd=str(GAME_EXE.parent))
    deadline = time.time() + 35
    while time.time() < deadline:
        p = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process left4dead2 -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowHandle -ne 0} | Select-Object -First 1).Id"], capture_output=True, text=True)
        if p.stdout.strip():
            break
        time.sleep(2)
    time.sleep(55)
    p = subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "tool" / "look_up_and_shot.ps1")], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    line = next((x for x in p.stdout.splitlines() if x.startswith("SHOT:")), None)
    if not line:
        raise RuntimeError((p.stdout + p.stderr)[-800:])
    src = Path(re.match(r"SHOT:\s+(.+?)\s+\d+ B", line).group(1))
    dst = WORK / "r80_cpu3_maze_c2.png"
    shutil.move(str(src), str(dst))
    print("SHOT", dst, line, flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
