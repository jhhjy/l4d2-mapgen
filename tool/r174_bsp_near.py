# -*- coding: utf-8 -*-
"""R174：按编译后的 BSP 实体盘点 metro_c3 出生点近旁道具。

VMF 里的 info_player_start 已过期，以 BSP ENT 为准；只读，不写地图。
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT = ROOT / "reports" / "r174_metro_c3_bsp_near.json"


def read_ents(path: Path) -> str:
    """读 LUMP_ENTITIES 文本。"""
    data = path.read_bytes()
    off, length = struct.unpack_from("<ii", data, 12)
    return data[off:off + length].decode("utf-8", "replace")


def parse_blocks(text: str) -> list[dict[str, str]]:
    """按花括号深度拆实体；忽略嵌套 brush 块。"""
    out: list[dict[str, str]] = []
    depth = 0
    cur: dict[str, str] | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if line == "{":
            depth += 1
            if depth == 1:
                cur = {}
            continue
        if line == "}":
            if depth == 1 and cur is not None:
                out.append(cur)
                cur = None
            depth -= 1
            continue
        if depth == 1 and cur is not None and line.startswith('"'):
            parts = line.split('"')
            if len(parts) >= 4:
                cur[parts[1]] = parts[3]
    return out


def vec(text: str) -> tuple[float, float, float] | None:
    """origin 字符串转三元组。"""
    parts = text.replace(",", " ").split()
    if len(parts) < 3:
        return None
    return tuple(float(p) for p in parts[:3])


def main() -> None:
    """输出出生点 700 单位内的模型实体。"""
    ents = parse_blocks(read_ents(BSP))
    spawns = [e for e in ents if e.get("classname") == "info_player_start"]
    if not spawns:
        raise SystemExit("没有 info_player_start")
    spawn = vec(spawns[0].get("origin", ""))
    rows = []
    for e in ents:
        model = e.get("model", "")
        if not model.startswith("models/"):
            continue
        pos = vec(e.get("origin", ""))
        if pos is None:
            continue
        dist = math.dist(pos, spawn)
        if dist <= 700:
            rows.append({
                "classname": e.get("classname", ""),
                "targetname": e.get("targetname", ""),
                "model": model,
                "origin": pos,
                "angles": e.get("angles", ""),
                "dist": round(dist, 1),
                "solid": e.get("solid", ""),
                "spawnflags": e.get("spawnflags", ""),
            })
    rows.sort(key=lambda r: r["dist"])
    result = {
        "spawn": {"origin": spawn, "angles": spawns[0].get("angles")},
        "count_near_700": len(rows),
        "props": rows,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
