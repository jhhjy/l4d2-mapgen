# -*- coding: utf-8 -*-
"""【R423 M2-14】曝光探针：在同一个机位连续改 tonemap 参数，验证哪个旋钮真正生效。

背景：把 SetAutoExposureMax 从 2.2 降到 1.6 后，实拍亮度与裁剪比例完全不变（190.4 / 46.87%）。
假设：明亮街景下自动曝光已经压到 min_exposure 一侧，max 不约束画面，需要动 min 或直接给固定曝光。
做法：一张图内连续做 4 次 setpos 同机位抓帧，中间用 ent_fire 改参数，逐帧量亮度对比。
"""

import ctypes
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r423_highrise_c1_shot as base   # 复用启动/控制台/抓图/亮度工具

MAP = "all15_highrise_r423h_c1"
ART = Path(r"D:\L4D2_Work\ALL15_gen\highrise")
OUT = Path(r"D:\L4D2_Work\R423_build")
GAME_EXE = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe"

# 与 R422 基线完全相同的机位（c1 corner1）：由 route[1] 回退 420u 得到
STAND_BACK = 420.0
CORNER_IDX = 1


def fire(hwnd: int, cmd: str) -> None:
    """发一条控制台命令（控制台需已打开）。"""
    base.send_command(hwnd, cmd)


def shot(hwnd: int, tag: str) -> Path | None:
    """关控制台后等曝光稳定再抓帧。"""
    base.close_console(hwnd)
    time.sleep(2.6)
    return base.capture(f"r423_probe_{tag}")


def main() -> int:
    """主流程：起图 → 摆机位 → 逐档改参数抓帧。"""
    meta = json.loads((ART / f"{MAP}.json").read_text(encoding="utf-8"))
    route = meta["route"]
    p_prev, p_cur = route[CORNER_IDX - 1], route[CORNER_IDX]
    dx, dy = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
    length = (dx * dx + dy * dy) ** 0.5 or 1.0
    ux, uy = dx / length, dy / length
    sx = p_cur[0] - ux * STAND_BACK
    sy = p_cur[1] - uy * STAND_BACK
    sz = base.terrain_height(meta, sx, sy) + 26.0
    yaw = __import__("math").degrees(__import__("math").atan2(uy, ux))

    if base.LOG.exists():
        base.LOG.unlink()
    proc = subprocess.Popen(
        [GAME_EXE, "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
         "-nogameoverlay", "+map", MAP],
        cwd=str(base.GAME_DIR),
    )
    hwnd = base.smoke.wait_window(proc)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    base.focus(hwnd)
    if not base.wait_map(MAP):
        print("MAP_LINE_WAIT_FAIL")
        return 4
    time.sleep(6.0)
    print("CONSOLE_BYTES=", base.LOG.stat().st_size if base.LOG.exists() else 0)

    base.ensure_console_open(hwnd)
    fire(hwnd, "sv_cheats 1")
    fire(hwnd, "noclip")
    fire(hwnd, f"setpos {sx:.2f} {sy:.2f} {sz:.2f}")
    fire(hwnd, "r_drawviewmodel 0")
    fire(hwnd, "cl_drawhud 0")
    fire(hwnd, "hidehud 1")
    fire(hwnd, f"setang 4 {yaw:.2f} 0")

    seq = [
        ("h0_default", []),                                                             # 地图自带 min1.0/max1.6/pbp5
        ("h1_min040", ["ent_fire tonemap_global SetAutoExposureMin 0.4"]),
        ("h2_min035", ["ent_fire tonemap_global SetAutoExposureMin 0.35"]),
        ("h3_min035_pbp2", ["ent_fire tonemap_global SetTonemapPercentBrightPixels 2"]),
        ("h4_min032", ["ent_fire tonemap_global SetAutoExposureMin 0.32"]),
    ]
    rows = []
    for tag, cmds in seq:
        if cmds:
            base.ensure_console_open(hwnd)
            for c in cmds:
                fire(hwnd, c)
        p = shot(hwnd, tag)
        if p:
            m = base_exposure(p, tag)
            rows.append(m)
            print("PROBE", m)
        else:
            print("SHOT_FAIL", tag)

    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        proc.kill()
    print("GAME_EXIT=", proc.poll())
    (OUT / "r423_tone_probe.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", OUT / "r423_tone_probe.json")
    return 0


def base_exposure(p: Path, tag: str) -> dict:
    """用 r423_exposure 的同一套口径量一张图。"""
    import r423_exposure as ex
    m = ex.measure(p)
    m["tag"] = tag
    return m


if __name__ == "__main__":
    raise SystemExit(main())
