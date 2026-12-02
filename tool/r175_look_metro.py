# -*- coding: utf-8 -*-
"""R175：metro_c1 默认机位向右小角度扫视，寻找新垃圾桶。"""
import ctypes, subprocess, time
from pathlib import Path
import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
BAD = ("STEAMAUTH","No Steam logon","Disconnect:","Error reading material","Material not found","not precached","CModelLoader","MapEntity","Engine Error","Leak","classname missing","Unable to load","Failed to load")

def center_cursor(hwnd):
    rect=ctypes.wintypes.RECT(); ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt=ctypes.wintypes.POINT(rect.right//2, rect.bottom//2)
    ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(pt))
    ctypes.windll.user32.SetCursorPos(pt.x, pt.y)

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
if cap.LOG.exists(): cap.LOG.unlink()
proc=subprocess.Popen([str(cap.EXE),"-novid","-console","-condebug","-windowed","-w","1280","-h","720","+cl_showpos","1","+map","metro_c1"],cwd=str(cap.GAME_DIR))
try:
    hwnd=0
    for _ in range(120):
        hwnd=cap.find_window()
        if hwnd: break
        if proc.poll() is not None:
            print(f"GAME_EXITED_EARLY={proc.returncode}"); raise SystemExit(3)
        time.sleep(0.6)
    cap.wait_map(); time.sleep(12.0)
    text=cap.LOG.read_text(encoding="utf-8",errors="ignore") if cap.LOG.exists() else ""
    bad=[p for p in BAD if p in text]
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
    if bad: raise SystemExit(6)
    center_cursor(hwnd); time.sleep(0.3); cap.focus(hwnd); time.sleep(1.5)
    cap.screenshot(hwnd, OUT/"r175_bin_center.png")
    for i in range(1,4):
        cap.move_mouse(300,0); time.sleep(0.5); cap.focus(hwnd)
        cap.screenshot(hwnd, OUT/f"r175_bin_right{i}.png")
        print(f"SHOT right{i}")
finally:
    close(proc)
