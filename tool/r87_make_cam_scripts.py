"""R87 全图体检机位脚本生成器。

把 15 张图各写一个 VScript：
- 四个 survivor 同时传送到机位坐标，镜头无论跟谁都落在同一处；
- 所有人模型缩到 0.001，避免第三人称/肩后视角把后背拍进画面；
- 实际俯仰和朝向由 r83_view.ps1 的 Bind2 里的 setang 控制。

坐标来源：
- 城市 c1 用 R85 已验收的 -1346,-1309,900；
- 麦田三图用 R60 旧机位 2872,4100,620；
- 迷宫三图用 maze_preview.cfg 的高位 2400,450,2320；
- 海岛/地铁/城市 c2/c3 用 BSP info_player_start 抬高后的机位。
"""
from __future__ import annotations

from pathlib import Path

VSCRIPT = Path(
    r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\scripts\vscripts"
)

# map: (x, y, z, pitch, yaw, 说明)
CAMS = {
    "island_c1": (2841.5, -339.8, 1100.0, 12.0, 119.4, "海岛 c1 出生点上方"),
    "island_c2": (-2318.3, -2374.8, 1550.0, 15.0, 52.2, "海岛 c2 出生点上方"),
    "island_c3": (-2122.0, -2122.0, 950.0, 12.0, 45.0, "海岛 c3 出生点上方"),
    "wheat_c1": (2872.0, 4100.0, 620.0, 12.0, 90.0, "麦田 c1 R60 机位"),
    "wheat_c2": (2872.0, 4100.0, 620.0, 12.0, 90.0, "麦田 c2 R60 机位"),
    "wheat_c3": (2872.0, 4100.0, 620.0, 12.0, 90.0, "麦田 c3 R60 机位"),
    "maze_alone": (2400.0, 450.0, 2320.0, 26.0, 90.0, "迷宫 c1 高位"),
    "maze_c2": (2400.0, 450.0, 2320.0, 26.0, 90.0, "迷宫 c2 高位"),
    "maze_c3": (2400.0, 450.0, 2320.0, 26.0, 90.0, "迷宫 c3 高位"),
    "metro_c1": (-2444.4, 4026.0, -636.0, 2.0, -78.4, "地铁 c1 出生走廊"),
    "metro_c2": (-3724.6, 2796.7, -636.0, 2.0, -4.6, "地铁 c2 出生走廊"),
    "metro_c3": (-794.4, -2019.4, -636.0, 2.0, 64.2, "地铁 c3 出生走廊"),
    "skyscraper_c1": (-1346.0, -1309.0, 900.0, 0.0, 0.0, "城市 c1 立面机位"),
    "skyscraper_c2": (-2957.7, -151.3, 700.0, 5.0, 31.5, "城市 c2 出生点上方"),
    "skyscraper_c3": (-1455.4, 2445.0, 800.0, 5.0, -2.1, "城市 c3 出生点上方"),
}


def main() -> None:
    for name, (x, y, z, pitch, yaw, note) in CAMS.items():
        text = f'''// R87 全图体检机位：{name}，{note}
// 四个 survivor 一起移动并缩到几乎不可见，避免第三人称拍到队友后背。
printl("R87_CAM_{name}");
local e = null;
local n = 0;
while ((e = Entities.FindByClassname(e, "player")) != null)
{{
    e.SetOrigin(Vector({x}, {y}, {z}));
    e.SetModelScale(0.001, 0.0);
    n++;
}}
printl("R87_CAM_{name}_PLAYERS=" + n);
'''
        path = VSCRIPT / f"r87_cam_{name}.nut"
        path.write_text(text, encoding="utf8")
        print(f"written {path.name}  pitch={pitch} yaw={yaw}")


if __name__ == "__main__":
    main()
