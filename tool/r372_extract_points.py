# -*- coding: utf-8 -*-
"""R372：从六份新类 VMF 里抽出「出生点 / 换关触发体中心」坐标。

为什么需要：
  M3 玩法验收要求 BOT 能从出生点走到关卡终点。离线判路网可达性时，
  需要两个引擎坐标：info_player_start 的 origin，以及 trigger_changelevel
  触发体的几何中心（触发体是 brush，实体 origin 往往是 0 0 0，不能用）。

做法：
  1. 逐字扫描 VMF 的 entity 块（大括号配对），只认 classname；
  2. info_player_start 取 origin；
  3. trigger_changelevel 取块内 solid 的 plane 三点，算轴对齐包围盒中心；
     同时记录它指向的下一张图（map 键），便于核对 c1→c2→c3→credits 链路；
  4. 结果写 D:\\L4D2_Work\\R372_nav\\points.json，供 r372_navpath_test.py 使用。

只读，不改任何工程/游戏文件。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GEN = Path(r"D:\L4D2_Work\ALL15_gen")
OUT_DIR = Path(r"D:\L4D2_Work\R372_nav")
OUT_JSON = OUT_DIR / "points.json"

MAPS = [
    ("cruise", "c1"), ("cruise", "c2"), ("cruise", "c3"),
    ("skyisle", "c1"), ("skyisle", "c2"), ("skyisle", "c3"),
]


def iter_entity_blocks(text: str):
    """按大括号配对切出每个 entity 块（原文子串）。"""
    for m in re.finditer(r'(?<![\w])entity\s*\{', text):
        start = m.end() - 1
        depth = 0
        i = start
        while i < len(text):
            ch = text[i]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    break
            i += 1
        yield text[start + 1:i]


def kv(block: str, key: str) -> str | None:
    """取实体块里某个键值对的值。"""
    m = re.search(r'"' + re.escape(key) + r'"\s+"([^"]*)"', block)
    return m.group(1) if m else None


def parse_vec(s: str | None):
    """把 "x y z" 解析成三元组。"""
    if not s:
        return None
    nums = re.findall(r'-?\d+(?:\.\d+)?', s)
    if len(nums) < 3:
        return None
    return [float(nums[0]), float(nums[1]), float(nums[2])]


def brush_bbox(block: str):
    """从块内所有 plane 三点式取包围盒（只适用于轴对齐刷子）。"""
    pts = []
    for pm in re.finditer(r'"plane"\s*"([^"]+)"', block):
        nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', pm.group(1))]
        if len(nums) >= 9:
            pts.append((nums[0], nums[1], nums[2]))
            pts.append((nums[3], nums[4], nums[5]))
            pts.append((nums[6], nums[7], nums[8]))
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = {}
    for typ, chap in MAPS:
        name = f"all15_{typ}_r354full_{chap}"
        vmf = GEN / typ / f"{name}.vmf"
        if not vmf.exists():
            print("MISSING", vmf)
            continue
        text = vmf.read_text(encoding="utf-8", errors="ignore")
        spawn = None
        exits = []
        for blk in iter_entity_blocks(text):
            cls = kv(blk, "classname")
            if cls == "info_player_start" and spawn is None:
                spawn = parse_vec(kv(blk, "origin"))
            elif cls == "trigger_changelevel":
                bb = brush_bbox(blk)
                center = None
                if bb:
                    # 触发体中心：x/y 取中值，z 取底面 + 8（近地，便于贴 nav 面）
                    center = [
                        round((bb[0] + bb[3]) / 2.0, 2),
                        round((bb[1] + bb[4]) / 2.0, 2),
                        round(bb[2] + 8.0, 2),
                    ]
                exits.append({
                    "map": kv(blk, "map"),
                    "bbox": bb,
                    "point": center,
                })
        result[name] = {
            "type": typ,
            "chapter": chap,
            "vmf": str(vmf),
            "spawn": spawn,
            "exits": exits,
        }
        ex = ", ".join(f"{e['map']}@{e['point']}" for e in exits)
        print(f"{name}: spawn={spawn} exits=[{ex}]")

    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("written:", OUT_JSON)


if __name__ == "__main__":
    main()
