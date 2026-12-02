# -*- coding: utf-8 -*-
"""R175：island_c3 开场镜头会原地扫视；按 W 接管视角后拍真实默认画面。"""
import ctypes, subprocess, time
from pathlib import Path
import r144_launch_capture as cap

OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
BAD = ("STEAMAUTH","No Steam logon","Disconnect:","Error reading material","Material not found","not precached","CModelLoader","MapEntity","Engine Error","Leak","classname missing","Unable to load","Failed to load")
VK_W = 0x57

def key_w(ms=180):
    """按住 W 一小段时间，结束开场镜头并落到玩家视角。"""
    ctypes.windll.user32.keybd_event(VK_W, 0, 0, 0)
    time.sleep(ms/1000)
    ctypes.windll.user32.keybd_event(VK_W, 0, 2, 0)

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
proc = subprocess.Popen([str(cap.EXE),"-novid","-console","-condebug","-windowed","-w","1280","-h","720","+cl_showpos","1","+map","island_c3"], cwd=str(cap.GAME_DIR))
try:
    hwnd=0
    for _ in range(120):
        hwnd=cap.find_window()
        if hwnd: break
        if proc.poll() is not None:
            print(f"GAME_EXITED_EARLY={proc.returncode}"); raise SystemExit(3)
        time.sleep(0.6)
    cap.wait_map()
    time.sleep(12.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    bad=[p for p in BAD if p in text]
    print(f"CONSOLE_BYTES={cap.LOG.stat().st_size} BAD={bad}")
    if bad: raise SystemExit(6)
    cap.focus(hwnd)
    key_w()
    time.sleep(2.0)
    cap.focus(hwnd)
    cap.screenshot(hwnd, OUT/"r175_bag_player.png")
    print("SHOT player")
finally:
    close(proc)
