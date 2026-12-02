# -*- coding: utf-8 -*-
"""R175：island_c3 向左分步转头，找到海滩睡袋的实拍机位。"""
import subprocess, time
from pathlib import Path
import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
BAD = ("STEAMAUTH","No Steam logon","Disconnect:","Error reading material","Material not found","not precached","CModelLoader","MapEntity","Engine Error","Leak","classname missing","Unable to load","Failed to load")

def close(proc):
    if proc.poll() is not None: return
    proc.terminate()
    try: proc.wait(timeout=8)
    except subprocess.TimeoutExpired: proc.kill()

for _ in range(20):
    if not cap.find_window(): break
    time.sleep(0.5)
else:
    print("EXISTING_GAME_WINDOW"); raise SystemExit(2)
cap.MAP = "island_c3"
if cap.LOG.exists(): cap.LOG.unlink()
proc = subprocess.Popen([str(cap.EXE),"-novid","-console","-condebug","-windowed","-w","1280","-h","720","+cl_showpos","1","+map","island_c3"], cwd=str(cap.GAME_DIR))
try:
    hwnd=0
    for _ in range(120):
        hwnd=cap.find_window()
        if hwnd: break
        if proc.poll() is not None:
            print(f"GAME_EXITED_EARLY={proc.returncode}"); raise SystemExit(3)
        time.sleep(0.6)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL"); raise SystemExit(5)
    time.sleep(18.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad=[p for p in BAD if p in text]
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
    if bad: raise SystemExit(6)
    cap.focus(hwnd)
    cap.screenshot(hwnd, OUT/"r175_bag_init.png")
    for i in range(1,5):
        cap.move_mouse(-380,0)
        time.sleep(0.6)
        cap.focus(hwnd)
        cap.screenshot(hwnd, OUT/f"r175_bag_left{i}.png")
        print(f"SHOT left{i}")
finally:
    close(proc)
