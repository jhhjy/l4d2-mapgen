# -*- coding: utf-8 -*-
"""R259：从 R257 地面出生 BOT 脚本派生 R259 版本。

关键修正：R258 的 r258_bot_edge.nut 把 BOT 直接放在 z384/z392 的悬空
NAV 面上，不能证明“从地面走上台”。R259 把 3 个 BOT 全部放回 area 283
真实地面（z376），让它们自行寻路经过 z388 踏步上 z400 主台。
"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "tool" / "r257_bot_probe.nut"
DST = ROOT / "tool" / "r259_bot_probe.nut"

text = SRC.read_text(encoding="utf-8")
old_spawns = """bot_spawns <- [
    Vector(-3095, -150, 376),
    Vector(-3060, -170, 376),
    Vector(-3115, -185, 376),
];"""
new_spawns = """// R259：3 个 BOT 全部放在 area 283 的真实屋顶地面上，
// 不再使用 R258 的 z384/z392 悬空 NAV 出生点。
bot_spawns <- [
    Vector(-2920, -210, 376),
    Vector(-2950, -180, 376),
    Vector(-2980, -200, 376),
];"""
if old_spawns not in text:
    raise RuntimeError("未找到 R257 bot_spawns 块")
text = text.replace(old_spawns, new_spawns)
text = text.replace(
    "// R257 临时 NAV/BOT 探针（只用于 _r257_bot_probe.bsp，不属于正式地图）。",
    "// R259 临时 NAV/BOT 探针（只用于 _r257_bot_probe.bsp，不属于正式地图）。",
)
text = text.replace(
    "// 目标：验证 R251 屋顶检修台北侧两级踏步在重建 NAV 后，BOT 能否从屋顶地面\n"
    "// 走上 24 高台面；同时检查旧 NAV 与新 BSP 头不匹配的问题。",
    "// 目标：验证按实体几何重建的 3 面 NAV 后，BOT 能否从 area 283 地面\n"
    "// 经 z388 北踏步走上 z400 主台；正式 VMF/BSP 不动。",
)
# 保留 R257_ 日志前缀，便于复用 R257 的 POS/NAVPATH 解析器。
text = text.replace("Vector(-3095, -150, 376)", "Vector(-2920, -210, 376)")
DST.write_text(text, encoding="utf-8")
print("BYTES", DST.stat().st_size, "PATH", DST)
