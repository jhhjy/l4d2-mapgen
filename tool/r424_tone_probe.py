# -*- coding: utf-8 -*-
"""【R424 M2-15】通用曝光探针：在出生机位（与 smoke 普查同机位）扫 SetAutoExposureMin。

用法：python tool\\r424_tone_probe.py --map all15_wheat_r407w_c1 --tag wheat_c1
      默认扫 w0/w1..w4 五档，输出 D:\\L4D2_Work\\R424_build\\r424_probe_<tag>.json。

与 R423 探针的差别：
1. 不 setpos——直接用出生机位，保证与 smoke 普查截图是同一取景；
2. 不隐藏 HUD——因为普查基线截图带 HUD，去掉会破坏可比性；
3. 地图名与输出前缀参数化，一个脚本可跑 wheat/metro/island 全部类型。
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r423_highrise_c1_shot as base   # 复用启动/控制台/抓图工具

GAME_EXE = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe"
OUT = Path(r"D:\L4D2_Work\R424_build")


def fire(hwnd: int, cmd: str) -> None:
    """发一条控制台命令（控制台需已打开）。"""
    base.send_command(hwnd, cmd)


def shot(hwnd: int, tag: str) -> Path | None:
    """关控制台、等曝光稳定后抓帧。"""
    base.close_console(hwnd)
    time.sleep(2.6)
    return base.capture(f"r424_probe_{tag}")


def main() -> int:
    """主流程：起图 → 等场景稳定（24s，与 smoke 一致）→ 逐档改 min 抓帧。"""
    ap = argparse.ArgumentParser(description="出生机位曝光扫档探针")
    ap.add_argument("--map", required=True, help="完整图名，如 all15_wheat_r407w_c1")
    ap.add_argument("--tag", required=True, help="输出前缀，如 wheat_c1")
    ap.add_argument("--wait", type=float, default=24.0, help="进图后稳定等待秒数（与 smoke 一致）")
    ap.add_argument("--levels", default="0.75,0.65,0.55,0.45",
                    help="逗号分隔的 SetAutoExposureMin 档位，默认 R424 五档（不含 w0 默认帧）")
    args = ap.parse_args()

    if base.LOG.exists():
        base.LOG.unlink()
    proc = subprocess.Popen(
        [GAME_EXE, "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
         "-nogameoverlay", "+map", args.map],
        cwd=str(base.GAME_DIR),
    )
    hwnd = base.smoke.wait_window(proc) if hasattr(base, "smoke") else base.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    base.focus(hwnd)
    if not base.wait_map(args.map):
        print("MAP_LINE_WAIT_FAIL")
        return 4
    time.sleep(args.wait)
    print("CONSOLE_BYTES=", base.LOG.stat().st_size if base.LOG.exists() else 0)

    # 只开作弊，不动机位、不隐藏 HUD
    base.ensure_console_open(hwnd)
    fire(hwnd, "sv_cheats 1")

    # 档位由 --levels 给出；w0 永远是未改动的默认帧（基线）
    levels = [x.strip() for x in args.levels.split(",") if x.strip()]
    seq = [("w0_default", [])]
    for i, lv in enumerate(levels, start=1):
        nm = "min" + lv.replace(".", "")
        seq.append((f"w{i}_{nm}", [f"ent_fire tonemap_global SetAutoExposureMin {lv}"]))
    rows = []
    for tag, cmds in seq:
        if cmds:
            base.ensure_console_open(hwnd)
            for c in cmds:
                fire(hwnd, c)
        p = shot(hwnd, f"{args.tag}_{tag}")
        if not p:
            print("SHOT_FAIL", tag)
            continue
        import r423_exposure as ex
        m = ex.measure(p)
        m["tag"] = tag
        rows.append(m)
        print("PROBE", m)

    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        proc.kill()
    print("GAME_EXIT=", proc.poll())

    out = OUT / f"r424_probe_{args.tag}.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
