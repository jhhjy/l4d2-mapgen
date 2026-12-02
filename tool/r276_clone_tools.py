# -*- coding: utf-8 -*-
"""R276：从 R275 工具克隆本轮版本，只改输出文件名与 round 字段。

探针地图名仍沿用 `_r275_bot_probe`（测试脚本里多处硬编码），避免改漏；
本轮产物统一写成 R276_*，不覆盖 R275 证据。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
TOOL = ROOT / "tool"

PROBE_PAIRS = [
    ("R275_bot_probe_bsp.json", "R276_bot_probe_bsp.json"),
    ('"round": "R275"', '"round": "R276"'),
]

BOT_PAIRS = [
    ("R275_maze_alone_bot_low_a", "R276_maze_alone_bot_low_a"),
    ("R275_maze_alone_bot_ramp_b", "R276_maze_alone_bot_ramp_b"),
    ("R275_maze_alone_bot_deck_c", "R276_maze_alone_bot_deck_c"),
    ("R275_maze_alone_bot_console", "R276_maze_alone_bot_console"),
    ("R275_maze_alone_bot_audit", "R276_maze_alone_bot_audit"),
    ("R275_bot_manifest", "R276_bot_manifest"),
    ("R275_bot_backup_", "R276_bot_backup_"),
    ('"round": "R275"', '"round": "R276"'),
]


def clone(src: str, dst: str, pairs: list[tuple[str, str]]) -> None:
    """读源码、成对替换、写回并报告命中数。"""
    text = (TOOL / src).read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise RuntimeError(f"{src} 里找不到 {old}")
        text = text.replace(old, new)
    (TOOL / dst).write_text(text, encoding="utf-8")
    print(f"{src} -> {dst} OK, {len(pairs)} 组替换")


if __name__ == "__main__":
    clone("r275_make_probe.py", "r276_make_probe.py", PROBE_PAIRS)
    clone("r275_maze_alone_bot.py", "r276_maze_alone_bot.py", BOT_PAIRS)
