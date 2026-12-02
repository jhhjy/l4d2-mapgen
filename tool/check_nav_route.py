"""检查爬山图导航网格是否覆盖整条盘山道。

用法：
    python tool/check_nav_route.py

读取：
    maps/maze_ascent.route.json        盘山道分段坐标
    <游戏目录>/left4dead2/maps/maze_ascent_nav.txt  nav_analyze 文本转储

输出：
    每一段按 0%,10%…100% 采样，找 170 单位内、z 差 55 内的导航面中心；
    缺失点会列出来。这个检查能快速发现“坡向写反/转角高台阶”导致的 nav 断层。
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = Path(os.environ.get("L4D2_GAME", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"))
NAV_TXT = GAME / "left4dead2" / "maps" / "maze_ascent_nav.txt"
ROUTE = ROOT / "maps" / "maze_ascent.route.json"

# nav_analyze 文本里每个 NAV AREA 都有一行 Center Position
CENTER_RE = re.compile(r"Center Position:\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)")


def read_nav_points() -> list[tuple[float, float, float]]:
    """读取导航面中心点；没有文本转储时抛错，提示先运行 nav_analyze。"""
    if not NAV_TXT.exists():
        raise SystemExit(f"缺少 nav 文本转储：{NAV_TXT}，请先在游戏里执行 nav_analyze")
    text = NAV_TXT.read_text(encoding="utf8", errors="ignore")
    return [(float(a), float(b), float(c)) for a, b, c in CENTER_RE.findall(text)]


def z_at(path: dict, x: float, y: float) -> float:
    """按路径分段的坡度计算采样点高度，逻辑与生成器 region_z_at 一致。"""
    if path["axis"] == "flat":
        return float(path["z0"])
    if path["axis"] == "x":
        t = (x - path["x0"]) / max(1.0, path["x1"] - path["x0"])
    else:
        t = (y - path["y0"]) / max(1.0, path["y1"] - path["y0"])
    t = max(0.0, min(1.0, t))
    return float(path["z0"]) + (float(path["z1"]) - float(path["z0"])) * t


def main() -> None:
    nav = read_nav_points()
    route = json.loads(ROUTE.read_text(encoding="utf8"))
    print(f"nav areas: {len(nav)}")
    print(f"max nav z: {max(p[2] for p in nav):.1f}")
    missing: list[str] = []
    checks = 0
    for path in route["paths"]:
        for i in range(11):
            t = i / 10.0
            x = path["x0"] + (path["x1"] - path["x0"]) * t
            y = path["y0"] + (path["y1"] - path["y0"]) * t
            z = z_at(path, x, y)
            checks += 1
            # 只在路径中心附近找 nav 面；半径 170 覆盖 300 宽路面的中心区
            hits = [
                p for p in nav
                if math.hypot(p[0] - x, p[1] - y) <= 170.0 and abs(p[2] - z) <= 55.0
            ]
            if not hits:
                missing.append(
                    f"{path['name']} t={t:.1f} ({x:.0f},{y:.0f}) z={z:.0f}"
                )
    print(f"route samples: {checks}, missing: {len(missing)}")
    for item in missing:
        print("  MISS", item)
    if not missing:
        print("PASS：整条盘山道都有高度匹配的 nav 面")


if __name__ == "__main__":
    main()
