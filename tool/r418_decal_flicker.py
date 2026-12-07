# -*- coding: utf-8 -*-
"""R418：M2-11 收尾——同机位两帧差分验 z-fighting 闪烁（只读实拍）。

思路：z-fighting 在同一相机、同一帧间会表现为像素来回跳（深度值抖动）。
所以把相机垂直压在斑马线上方，间隔约 1.2s 连拍两张；若两帧像素几乎一致，
说明同面重叠已消除；若大片像素差 >8，则仍有闪烁。

约束：截图只走 tool\\capture-game.ps1（经 base.capture），一次一个游戏实例。
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base   # noqa: E402
import r339_campaign_smoke as smoke      # noqa: E402
from PIL import Image, ImageChops         # noqa: E402

VMF = Path(r"D:\L4D2_Work\ALL15_gen\highrise\all15_highrise_r417h_c3.vmf")
MAP = "all15_highrise_r417h_c3"
PLANE = re.compile(r'"plane"\s*"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"')
MAT = re.compile(r'"material"\s*"([^"]+)"')
ALLOW = {"missing stringtable dictionary"}


def find_crosswalk(vmf: Path) -> tuple[float, float, float, float]:
    """在 VMF 里找面积最大的斑马线板，返回 (x, y, top_z, 估算面积)。"""
    # VMF 是 CRLF，先归一成 LF 再按行块切分（R412/R415 同坑）
    txt = vmf.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    best = None
    for blk in re.split(r"\n\s*solid\s*\n", txt)[1:]:   # solid 前有制表符
        # 不按第一个 "}" 截断（那是 side 的收尾，会把 plane 全切掉），整块用到下一个 solid 前
        if "concrete/roadcrosswalk_overlay" not in blk.lower():   # VMF 材质名可能是大写
            continue
        pts = []
        for m in PLANE.finditer(blk):
            for g in m.groups():
                x, y, z = (float(t) for t in g.split())
                pts.append((x, y, z))
        if len(pts) < 12:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
        area = (max(xs) - min(xs)) * (max(ys) - min(ys))
        rec = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, max(zs), area)
        if best is None or rec[3] > best[3]:
            best = rec
    if best is None:
        raise SystemExit("NO_CROSSWALK_FOUND")
    return best


def diff_stats(a: Path, b: Path) -> dict:
    """逐像素差分（每 4px 采样），meanDiff 与 >8 的占比。"""
    A = Image.open(a).convert("RGB"); B = Image.open(b).convert("RGB")
    if A.size != B.size:
        B = B.resize(A.size)
    d = ImageChops.difference(A, B); px = d.load(); w, h = d.size
    tot = 0.0; cnt = 0; n = 0
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            r, g, bb = px[x, y]
            m = (r + g + bb) / 3
            tot += m
            if m > 8:
                cnt += 1
            n += 1
    return {"mean": round(tot / n, 2), "pct_gt8": round(100.0 * cnt / n, 2), "samples": n}


def main() -> int:
    x, y, top, area = find_crosswalk(VMF)
    print(f"CROSSWALK x={x:.1f} y={y:.1f} top={top:.1f} aabbArea={area:.0f}", flush=True)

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
    base.focus(hwnd); base.MAP = MAP
    if not base.wait_map(MAP):
        print("WAIT_MAP_FAIL", flush=True); base.quit_game(hwnd); return 6
    time.sleep(18.0)
    errs = [e for e in base.console_errors() if e not in ALLOW]
    print("PRECHECK_ERRORS=", errs, flush=True)
    if errs:
        print("ABORT_BEFORE_KEYPRESS", flush=True); base.quit_game(hwnd); return 6

    # 相机垂直压顶：俯角 -89°，离板面 260u，noclip 防掉落
    # 每条命令之间留 0.35s：一次猛灌会在 noclip 生效前丢 setang（R418 首拍教训）
    # setpos 会把控制台踢掉，后续命令全部丢失（R418 前两拍实证），
    # 所以每条命令都重新聚焦 + 重开控制台，再发下一条。
    for cmd in ("sv_cheats 1", "noclip", f"setpos {x:.2f} {y:.2f} {top + 260:.2f}",
                "setang -89 0 0", "r_drawviewmodel 0", "cl_drawhud 0"):
        base.focus(hwnd)
        if base.ensure_console_open(hwnd):
            base.send_command(hwnd, cmd)
            base.close_console(hwnd)
        time.sleep(0.45)
    time.sleep(2.5)

    p1 = base.capture("r418_c3_crosswalk_f1")
    time.sleep(1.2)
    p2 = base.capture("r418_c3_crosswalk_f2")
    st = diff_stats(p1, p2)
    print("SHOTS", p1, p2, flush=True)
    print("DIFF", st, flush=True)

    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        proc.kill(); time.sleep(2.0)
    print("GAME_EXIT=", proc.poll(), flush=True)

    out = Path(r"D:\L4D2_Work\R418_build\r418_flicker.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"map": MAP, "crosswalk": {"x": x, "y": y, "top": top},
                               "frames": [str(p1), str(p2)], "diff": st}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print("WROTE", out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
