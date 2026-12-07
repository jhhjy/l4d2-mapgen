# -*- coding: utf-8 -*-
"""R419：M2-11 收尾——highrise c3 斑马线俯视三帧差分（cfg exec 版）。

背景（R418 失败教训）：
  R418 用「每条命令重开控制台」的方式摆机位，结果 setpos 之后控制台被踢，
  setang / cl_drawhud 全部丢失，画面停在水平视角，差分数据作废。
  R414 的成功做法是「一次开控制台、顺序发完整串命令」。

本轮再稳一档：把整串机位命令写进 cfg，用一条 `exec` 执行——
控制台只需要发一条命令，setpos 之后就算控制台掉了也不影响后续指令，
因为它们已经在 cfg 里排队执行。末尾加 `getpos` 把真实坐标与角度回显到
console.log，作为「机位是否真的落到斑马线上」的硬证据。

约束（用户规则）：
  * 截图只走 tool\\capture-game.ps1 -Once -OutDir D:\\L4D2_Work\\shots（经 base.capture）；
  * 一次只跑一个游戏实例，拍完用控制台 quit 退出并等进程结束；
  * 按键前先清空并预检 console.log，出现致命错误就中止不按键；
  * 三帧同机位（间隔 1.2s），逐像素差分统计 mean 与 >8 占比（每 4px 采样）。
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base   # noqa: E402  窗口/控制台/截图基础设施
import r339_campaign_smoke as smoke      # noqa: E402  启动参数与 wait_window
from PIL import Image, ImageChops         # noqa: E402

VMF = Path(r"D:\L4D2_Work\ALL15_gen\highrise\all15_highrise_r417h_c3.vmf")
MAP = "all15_highrise_r417h_c3"
OUT = Path(r"D:\L4D2_Work\R419_build")
CFG = base.GAME_DIR / "left4dead2" / "cfg" / "r419_crosswalk.cfg"
PLANE = re.compile(r'"plane"\s*"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"')
ALLOW = {"missing stringtable dictionary"}


def find_crosswalk(vmf: Path) -> tuple[float, float, float, float]:
    """在 VMF 里找面积最大的斑马线板，返回 (x, y, top_z, 估算面积)。

    与 R418 相同的坑：solid 前有制表符、材质名大小写不定、
    不能按第一个 "}" 截断（那是 side 的收尾）。
    """
    txt = vmf.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    best = None
    for blk in re.split(r"\n\s*solid\s*\n", txt)[1:]:
        if "concrete/roadcrosswalk_overlay" not in blk.lower():
            continue
        pts = []
        for m in PLANE.finditer(blk):
            for g in m.groups():
                x, y, z = (float(t) for t in g.split())
                pts.append((x, y, z))
        if len(pts) < 12:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        rec = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, max(zs), area)
        if best is None or rec[3] > best[3]:
            best = rec
    if best is None:
        raise SystemExit("NO_CROSSWALK_FOUND")
    return best


def diff_stats(a: Path, b: Path) -> dict:
    """逐像素差分（每 4px 采样），mean 与 >8 的占比（与 R418 同口径）。"""
    A = Image.open(a).convert("RGB")
    B = Image.open(b).convert("RGB")
    if A.size != B.size:
        B = B.resize(A.size)
    d = ImageChops.difference(A, B)
    px = d.load()
    w, h = d.size
    tot, cnt, n = 0.0, 0, 0
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            r, g, bb = px[x, y]
            m = (r + g + bb) / 3
            tot += m
            if m > 8:
                cnt += 1
            n += 1
    return {"mean": round(tot / n, 2), "pct_gt8": round(100.0 * cnt / n, 2), "samples": n}


def brightness(path: Path) -> float:
    """按 Rec.709 算平均亮度（每 8px 采样），与 R406/R410 口径一致。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    im = im.resize((max(1, w // 8), max(1, h // 8)))
    px = list(im.getdata())
    total = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px)
    return total / max(1, len(px))


def parse_getpos(line: str) -> tuple[float, float, float, float] | None:
    """把 getpos 回显解析成 (x, y, z, pitch)；格式 setpos x y z;setang p y r。"""
    m = re.search(r"setpos\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+).*?setang\s+([-\d.]+)", line)
    if not m:
        return None
    return tuple(float(g) for g in m.groups())  # type: ignore[return-value]


def last_getpos(before_len: int) -> str:
    """取 console.log 新增部分里最后一条 getpos 回显。"""
    txt = base.log_text()
    tail = txt[before_len:] if before_len < len(txt) else txt[-4000:]
    hits = [ln.strip() for ln in tail.splitlines() if ln.strip().lower().startswith("setpos ")]
    return hits[-1] if hits else ""


def place_camera(hwnd: int, x: float, y: float, z: float, pitch: float) -> str:
    """R414 同款链路：一次开控制台，逐条发命令（间隔 0.35s），末尾 getpos 自检。

    第一次 setpos 若被吞（R419 首跑证据：cfg exec 里 setpos 未生效），
    在控制台仍然打开的状态下补发一次 setpos + setang，再 getpos 复核。
    """
    base.focus(hwnd)
    if not base.ensure_console_open(hwnd):
        return "CONSOLE_OPEN_FAIL"
    mark = len(base.log_text())
    base.send_command(hwnd, "cancelselect")
    base.send_command(hwnd, "sv_cheats 1")
    base.send_command(hwnd, "noclip")
    base.send_command(hwnd, f"setpos {x:.2f} {y:.2f} {z:.2f}")
    base.send_command(hwnd, f"setang {pitch:.1f} 0 0")
    base.send_command(hwnd, "r_drawviewmodel 0")
    base.send_command(hwnd, "cl_drawhud 0")
    base.send_command(hwnd, "hidehud 1")
    base.send_command(hwnd, "getpos")
    time.sleep(0.6)
    line = last_getpos(mark)
    got = parse_getpos(line) if line else None
    if got is None or abs(got[0] - x) > 40 or abs(got[1] - y) > 40 or abs(got[2] - z) > 40:
        # 补发一次：控制台不关，避免 setpos 与关控制台抢同一帧
        base.send_command(hwnd, f"setpos {x:.2f} {y:.2f} {z:.2f}")
        base.send_command(hwnd, f"setang {pitch:.1f} 0 0")
        base.send_command(hwnd, "getpos")
        time.sleep(0.6)
        line = last_getpos(mark)
        got = parse_getpos(line) if line else None
    base.close_console(hwnd)
    ok = "-"
    if got:
        ok = "OK" if (abs(got[0] - x) <= 40 and abs(got[1] - y) <= 40 and abs(got[2] - z) <= 40) else "MISMATCH"
    return f"{ok} {line}"


def main() -> int:
    """摆机位 → 三帧 → 差分 → 退出。"""
    x, y, top, area = find_crosswalk(VMF)
    print(f"CROSSWALK x={x:.1f} y={y:.1f} top={top:.1f} aabbArea={area:.0f}", flush=True)
    cam_z = top + 260.0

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

    gp = place_camera(hwnd, x, y, cam_z, 89.0)
    print("GETPOS=", gp, flush=True)
    time.sleep(2.5)

    f1 = base.capture("r419_c3_crosswalk_f1")
    time.sleep(1.2)
    f2 = base.capture("r419_c3_crosswalk_f2")
    time.sleep(1.2)
    f3 = base.capture("r419_c3_crosswalk_f3")

    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        proc.kill()
        time.sleep(2.0)
    print("GAME_EXIT=", proc.poll(), flush=True)

    if not (f1 and f2 and f3):
        print("CAPTURE_FAIL", f1, f2, f3, flush=True)
        return 6
    st12 = diff_stats(f1, f2)
    st23 = diff_stats(f2, f3)
    st13 = diff_stats(f1, f3)
    br = {p.name: round(brightness(p), 1) for p in (f1, f2, f3)}
    print("SHOTS", f1, f2, f3, flush=True)
    print("DIFF12", st12, flush=True)
    print("DIFF23", st23, flush=True)
    print("DIFF13", st13, flush=True)
    print("BRIGHT", br, flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    rec = {
        "map": MAP,
        "crosswalk": {"x": round(x, 1), "y": round(y, 1), "top": round(top, 1), "aabb_area": round(area)},
        "camera": {"z_off": 260, "pitch": 89},
        "getpos": gp,
        "frames": [str(f1), str(f2), str(f3)],
        "bytes": [f1.stat().st_size, f2.stat().st_size, f3.stat().st_size],
        "bright": br,
        "diff_12": st12,
        "diff_23": st23,
        "diff_13": st13,
    }
    outp = OUT / "r419_flicker.json"
    outp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", outp, outp.stat().st_size, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
