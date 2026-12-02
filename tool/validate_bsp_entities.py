"""检查 15 张成品图的 BSP ENTITIES lump 是否是合法的顶层实体块序列。

判据：
1. 每个实体块必须以 { 开头、以 } 结尾；
2. 块与块之间只能有空白/NUL，不能出现裸的 entity 关键字；
3. worldspawn 和 env_fog_controller 必须存在（迷宫是本次补的雾）。
"""
from __future__ import annotations

import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = [
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
]


def bsp_path(name: str) -> Path:
    p = ROOT / "maps" / "campaign" / f"{name}.bsp"
    if not p.exists():
        p = ROOT / "maps" / f"{name}.bsp"
    return p


def blocks(text: str):
    out = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            depth += 1
            if depth == 1:
                start = i
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(text[start:i + 1])
                start = None
    return out


def main():
    ok = 0
    for name in MAPS:
        raw = bsp_path(name).read_bytes()
        off, length, _, _ = struct.unpack_from("<iiii", raw, 12)
        text = raw[off:off + length].decode("utf8", "ignore").rstrip("\x00")
        bs = blocks(text)
        # 顶层字符覆盖率：去掉所有实体块后应该只剩空白
        residue = text
        for b in bs:
            residue = residue.replace(b, "", 1)
        good = (
            len(bs) > 0
            and residue.strip() == ""
            and '"classname" "worldspawn"' in text
            and '"classname" "env_fog_controller"' in text
        )
        print(f"{name:14} blocks={len(bs):3d} residue={residue.strip()[:40]!r} {'OK' if good else 'FAIL'}")
        ok += int(good)
    print(f"SUMMARY {ok}/{len(MAPS)} OK")


if __name__ == "__main__":
    main()
