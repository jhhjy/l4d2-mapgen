# -*- coding: utf-8 -*-
"""R422：wheat c1「空城」核实实拍——红谷仓 + 农舍是否存在。

做法（复用 R421 已验证的机位链路）：
  1. 从 VMF 探针拿到两座红谷仓与两栋农舍的坐标（farm_probe.json）；
  2. 进游戏后一次开控制台，顺序发 cancelsel / sv_cheats / noclip / setpos / setang /
     r_drawviewmodel / cl_drawhud / hidehud / getpos，用 getpos 回显硬校验机位；
  3. 两个机位各拍一张：① 谷仓全景（南侧 1400u、抬高 520u、俯角 25.6°）
     ② 谷仓 3/4 近景（西南 1273u、抬高 260u、俯角 17.9°）；
  4. 退出游戏并核对进程结束。

约束：截图只走 tool\\capture-game.ps1；一次只跑一个游戏实例；按键前先预检 console.log。
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base   # noqa: E402  窗口/控制台/截图基础设施
import r339_campaign_smoke as smoke      # noqa: E402  启动参数与 wait_window
from PIL import Image                    # noqa: E402

MAP = "all15_wheat_r407w_c1"
OUT = Path(r"D:\L4D2_Work\R422_build")
ALLOW = {"missing stringtable dictionary"}

# 机位：由 farm_probe.py 的几何结果算出（谷仓1 中心 -1253,2526，墙顶 693 / 屋顶顶 843）
CAMS = [
    {"name": "r422_wheat_c1_barn_wide", "x": -1253.0, "y": 1126.0, "z": 1363.0,
     "yaw": 90.0, "pitch": 25.6, "desc": "谷仓全景：南侧 1400u、抬高 520u、俯角 25.6°"},
    {"name": "r422_wheat_c1_house_top", "x": -2373.0, "y": -621.0, "z": 994.0,
     "yaw": 0.0, "pitch": 89.0, "desc": "农舍俯视：正上方 400u、pitch 89（与 R421 同口径）"},
]


def brightness(path: Path) -> float:
    """Rec.709 平均亮度（每 8px 采样，与历轮同口径）。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    im = im.resize((max(1, w // 8), max(1, h // 8)))
    px = list(im.getdata())
    return sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px) / max(1, len(px))


def parse_getpos(line: str) -> tuple[float, float, float, float] | None:
    """解析 getpos 回显：setpos x y z; setang pitch yaw roll。"""
    m = re.search(r"setpos\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+).*?setang\s+([-\d.]+)\s+([-\d.]+)", line)
    if not m:
        return None
    return tuple(float(g) for g in m.groups())  # type: ignore[return-value]


def last_getpos(before_len: int) -> str:
    """取 console.log 新增部分里最后一条 getpos 回显。"""
    txt = base.log_text()
    tail = txt[before_len:] if before_len < len(txt) else txt[-4000:]
    hits = [ln.strip() for ln in tail.splitlines() if ln.strip().lower().startswith("setpos ")]
    return hits[-1] if hits else ""


def place_camera(hwnd: int, cam: dict) -> str:
    """一次开控制台、顺序发完整串命令，末尾 getpos 自检（R414/R421 同款）。"""
    base.focus(hwnd)
    if not base.ensure_console_open(hwnd):
        return "CONSOLE_OPEN_FAIL"
    mark = len(base.log_text())
    base.send_command(hwnd, "cancelselect")
    base.send_command(hwnd, "sv_cheats 1")
    base.send_command(hwnd, "noclip")
    base.send_command(hwnd, f"setpos {cam['x']:.2f} {cam['y']:.2f} {cam['z']:.2f}")
    base.send_command(hwnd, f"setang {cam['pitch']:.1f} {cam['yaw']:.1f} 0")
    base.send_command(hwnd, "r_drawviewmodel 0")
    base.send_command(hwnd, "cl_drawhud 0")
    base.send_command(hwnd, "hidehud 1")
    base.send_command(hwnd, "getpos")
    time.sleep(0.8)
    line = last_getpos(mark)
    got = parse_getpos(line) if line else None
    if got is None or abs(got[0] - cam["x"]) > 40 or abs(got[1] - cam["y"]) > 40 or abs(got[2] - cam["z"]) > 40:
        # 补发一次（控制台不关，避免 setpos 与关控制台抢同一帧）
        base.send_command(hwnd, f"setpos {cam['x']:.2f} {cam['y']:.2f} {cam['z']:.2f}")
        base.send_command(hwnd, f"setang {cam['pitch']:.1f} {cam['yaw']:.1f} 0")
        base.send_command(hwnd, "getpos")
        time.sleep(0.8)
        line = last_getpos(mark)
        got = parse_getpos(line) if line else None
    base.close_console(hwnd)
    if not got:
        return "NO_GETPOS " + line
    ok = "OK" if (abs(got[0] - cam["x"]) <= 40 and abs(got[1] - cam["y"]) <= 40 and abs(got[2] - cam["z"]) <= 40) else "MISMATCH"
    return f"{ok} {line}"


def main() -> int:
    """进图 → 预检 → 两个机位各抓一张 → 退出。"""
    if base.LOG.exists():
        base.LOG.unlink()
    proc = smoke.subprocess.Popen(
        [str(base.EXE), "-novid", "-console", "-condebug", "-windowed",
         "-w", "1280", "-h", "720", "-nogameoverlay", "+map", MAP],
        cwd=str(base.GAME_DIR),
    )
    hwnd = smoke.wait_window(proc)
    if not hwnd:
        print("NO_GAME_WINDOW", proc.poll(), flush=True)
        return 6
    base.focus(hwnd)
    base.MAP = MAP
    if not base.wait_map(MAP):
        print("WAIT_MAP_FAIL", flush=True)
        base.quit_game(hwnd)
        return 6
    time.sleep(18.0)
    errs = [e for e in base.console_errors() if e not in ALLOW]
    print("PRECHECK_ERRORS=", errs, flush=True)
    if errs:
        print("ABORT_BEFORE_KEYPRESS", flush=True)
        base.quit_game(hwnd)
        return 6

    records = []
    for cam in CAMS:
        gp = place_camera(hwnd, cam)
        print(f"GETPOS[{cam['name']}]=", gp, flush=True)
        time.sleep(2.5)
        shot = base.capture(cam["name"])
        if shot is None:
            print("CAPTURE_FAIL", cam["name"], flush=True)
            records.append({**cam, "getpos": gp, "shot": None})
            continue
        records.append({**cam, "getpos": gp, "shot": str(shot),
                        "bytes": shot.stat().st_size, "bright": round(brightness(shot), 1)})
        print("SHOT", shot, shot.stat().st_size, flush=True)

    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        proc.kill()
        time.sleep(2.0)
    print("GAME_EXIT=", proc.poll(), flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "r422_farm_shots.json"
    p.write_text(json.dumps({"map": MAP, "cams": records}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", p, p.stat().st_size, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
