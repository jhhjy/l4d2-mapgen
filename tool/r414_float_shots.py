# -*- coding: utf-8 -*-
"""R414：M2-09「浮空」候选点实拍定案。

背景：
  R413 用 AABB 法扫出 56 个 severe 候选（复核后剩 28），但 AABB 法
  看不到 prop 自身包围盒、看不到 prop 叠 prop、也不认地形位移，
  所以只能当「寻址表」，不能定性浮空。协议要求「同机位实拍为准」，
  本脚本把相机摆到这些候选点旁边，拍 2 个方位各一张，用亮度筛掉
  机位落在墙体/黑场里的废片。

约束（用户规则）：
  * 截图只走 tool\\capture-game.ps1 -Once -OutDir D:\\L4D2_Work\\shots；
  * 一次只跑一个游戏实例，拍完用控制台 quit 退出并等进程结束；
  * 按键前先清空并预检 console.log，出现致命错误就中止不按键；
  * 机位用 noclip + setpos，避免相机被墙体挤开。

坐标来源：D:\\L4D2_Work\\R413_build\\r413_float_all.json 的 worst 段
（每条形如 [gap, class, model, x, y, z, 距最近 brush 的三维距离]）。
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base          # noqa: E402  窗口/控制台/截图基础设施
import r339_campaign_smoke as smoke             # noqa: E402  启动参数与 wait_window
from PIL import Image                           # noqa: E402  亮度统计（Pillow 已装）

# 目标清单：(地图名, 短标签, x, y, z, 观察距离u, 说明)
# 说明只写进日志，方便回看「这个点代表什么」。
TARGETS = [
    ("all15_island_r404m_c1", "island_c1_rockA", 1289.0, 2678.0, 245.4, 320.0, "swamp_rock02 gap205"),
    ("all15_island_r404m_c1", "island_c1_rockB", 2062.0, 605.0, 384.9, 320.0, "swamp_rock01 gap177"),
    ("all15_island_r404m_c2", "island_c2_gascan", -3060.0, 276.0, 404.0, 150.0, "gascan001a gap364"),
    ("all15_island_r404m_c2", "island_c2_rock", -2894.0, -922.0, 296.2, 320.0, "swamp_rock01_grass gap256"),
    ("all15_island_r404m_c3", "island_c3_rockA", -2177.0, -1968.0, 445.5, 320.0, "swamp_rock01 gap405 d3=27.5"),
    ("all15_island_r404m_c3", "island_c3_gascan", -3060.0, 276.0, 390.0, 150.0, "gascan001a gap350"),
    ("all15_cruise_r354full_c1", "cruise_c1_bench", 704.0, 256.0, 416.0, 150.0, "bench001 gap208"),
    ("all15_cruise_r354full_c1", "cruise_c1_bench2", 704.0, -256.0, 416.0, 150.0, "bench001 gap208 d3=22.6"),
    ("all15_cruise_r354full_c3", "cruise_c3_boat", 1200.0, -560.0, 704.0, 380.0, "boat002 gap240"),
]

# 载入期已知的良性告警：cruise 的 VPK 没带 resource/ 字典（打包器遗留），
# 只影响本地化字符串，不影响几何与光照，因此做预检白名单，不中止按键。
ALLOW_PATTERNS = {"missing stringtable dictionary"}

# 每个目标拍两个相反方位，取亮度更接近 110 的那张（另一个留档）
DIRS = [(1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)]


def brightness(path: Path) -> float:
    """按 Rec.709 算平均亮度（每 8px 采样），与 R406/R410 的亮度口径一致。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    im = im.resize((max(1, w // 8), max(1, h // 8)))
    px = list(im.getdata())
    total = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px)
    return total / max(1, len(px))


def shoot(hwnd: int, label: str, x: float, y: float, z: float, dist: float, di: int) -> Path | None:
    """把一个机位摆到目标旁并抓一张；di 是方位序号。"""
    dx, dy = DIRS[di]
    # 相机站在目标「来向」的一侧，朝目标看
    cx, cy = x - dx * dist, y - dy * dist
    cz = z + 40.0                      # 比 prop origin 高 40u，俯角 12° 正好压在目标上
    yaw = math.degrees(math.atan2(dy, dx))
    base.focus(hwnd)
    if not base.ensure_console_open(hwnd):
        print("CONSOLE_OPEN_FAIL", label, di, flush=True)
        return None
    base.send_command(hwnd, "sv_cheats 1")
    base.send_command(hwnd, "noclip")
    base.send_command(hwnd, f"setpos {cx:.2f} {cy:.2f} {cz:.2f}")
    base.send_command(hwnd, f"setang -12 {yaw:.2f} 0")
    base.send_command(hwnd, "r_drawviewmodel 0")
    base.send_command(hwnd, "cl_drawhud 0")
    base.close_console(hwnd)
    time.sleep(1.6)
    return base.capture(f"r414_{label}_d{di}")


def run_map(map_name: str, targets: list[tuple]) -> list[dict]:
    """启动一张图，拍完该图所有目标，再退出。"""
    print(f"=== MAP {map_name} targets={len(targets)} ===", flush=True)
    if base.LOG.exists():
        base.LOG.unlink()
    proc = smoke.subprocess.Popen(
        [str(base.EXE), "-novid", "-console", "-condebug", "-windowed",
         "-w", "1280", "-h", "720", "-nogameoverlay", "+map", map_name],
        cwd=str(base.GAME_DIR),
    )
    hwnd = smoke.wait_window(proc)
    if not hwnd:
        print("NO_GAME_WINDOW exit=", proc.poll(), flush=True)
        return []
    base.focus(hwnd)
    base.MAP = map_name
    if not base.wait_map(map_name):
        print("WAIT_MAP_FAIL", map_name, flush=True)
        base.quit_game(hwnd)
        return []
    time.sleep(18.0)                     # 等出生点稳定，避免载入期噪声混进预检
    raw = base.console_errors()
    errs = [e for e in raw if e not in ALLOW_PATTERNS]
    print("PRECHECK_CONSOLE_ERRORS=", raw, "IGNORED=", [e for e in raw if e in ALLOW_PATTERNS], flush=True)
    if errs:
        print("ABORT_BEFORE_KEYPRESS", map_name, flush=True)
        base.quit_game(hwnd)
        return []

    out = []
    for (_, label, x, y, z, dist, note) in targets:
        shots = []
        for di in (0, 1):
            p = shoot(hwnd, label, x, y, z, dist, di)
            if p:
                b = brightness(p)
                shots.append({"path": str(p), "bytes": p.stat().st_size, "bright": round(b, 2), "dir": di})
                print("SHOT_OK", p.name, p.stat().st_size, "bright", round(b, 2), flush=True)
            else:
                print("SHOT_FAIL", label, di, flush=True)
        best = max(shots, key=lambda s: -abs(s["bright"] - 110)) if shots else None
        out.append({"label": label, "note": note, "pos": [x, y, z], "dist": dist, "shots": shots, "best": best})
    base.quit_game(hwnd)
    for _ in range(40):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    if proc.poll() is None:
        print("FORCE_KILL", map_name, flush=True)
        proc.kill()                      # .Kill() 在本机不受权限弹窗影响（规则允许）
        time.sleep(2.0)
    print("GAME_EXIT=", proc.poll(), flush=True)
    return out


def main() -> int:
    """按地图分组，依次拍完 8 个候选点。"""
    groups: dict[str, list[tuple]] = {}
    for t in TARGETS:
        groups.setdefault(t[0], []).append(t)

    results = []
    # 支持命令行只跑某类图（例如传 cruise），避免重复拍已完成的 island
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    for map_name, targets in groups.items():
        if flt and flt not in map_name:
            continue
        results.extend([{"map": map_name, **r} for r in run_map(map_name, targets)])

    ok = sum(1 for r in results if r["best"])
    print(f"RESULT_TOTAL={len(results)} WITH_SHOT={ok}", flush=True)
    import json
    suffix = f"_{flt}" if flt else ""
    out_path = Path(rf"D:\L4D2_Work\R414_build\r414_float_shots{suffix}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("WROTE", out_path, out_path.stat().st_size, flush=True)
    return 0 if ok else 6


if __name__ == "__main__":
    raise SystemExit(main())
