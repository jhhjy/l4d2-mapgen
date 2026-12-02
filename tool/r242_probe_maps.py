# -*- coding: utf-8 -*-
"""R242 只读审计：解析 metro_c3 / skyscraper_c3 的 VMF 实体、刷子材质与可疑落点。

不修改任何 VMF/BSP。输出 JSON 供选题使用：
- 实体类计数、玩家出生点、地图范围
- 世界刷/实体刷材质计数
- 静态道具/动态道具 origin 与模型
- 低高度/贴地异常候选（只做提示，不下结论）
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ["metro_c3", "skyscraper_c3"]
OUT = ROOT / "reports" / "r242_map_probe.json"

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')


def balanced_block(src: str, start: int) -> tuple[int, str]:
    """从 start 处的 '{' 开始，返回配对 '}' 结束位置与整段文本。"""
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
            if depth == 0:
                return i + 1, src[start:i + 1]
    raise ValueError("unbalanced block")


def iter_entities(src: str):
    """只遍历顶层 entity 块；实体内部的 solid 不当作世界刷。"""
    for m in re.finditer(r"entity\s*\{", src):
        end, block = balanced_block(src, m.end() - 1)
        yield block


def top_keys(block: str) -> dict[str, str]:
    """提取实体块第一层的 key/value（跳过嵌套 solid/connections）。"""
    out: dict[str, str] = {}
    # balanced_block 返回的 block 自带最外层花括号；先剥掉，避免把第一层键误判为嵌套。
    if block.startswith("{") and block.endswith("}"):
        block = block[1:-1]
    i = 0
    depth = 0
    while i < len(block):
        ch = block[i]
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth -= 1
            i += 1
            continue
        if depth == 0 and ch == '"':
            j = block.find('"', i + 1)
            if j < 0:
                break
            key = block[i + 1:j]
            k = j + 1
            while k < len(block) and block[k].isspace():
                k += 1
            if k < len(block) and block[k] == '"':
                l = block.find('"', k + 1)
                if l < 0:
                    break
                val = block[k + 1:l]
                if key not in out:
                    out[key] = val
                i = l + 1
                continue
            i = k
            continue
        i += 1
    return out


def brush_bbox(block: str):
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    if len(pts) != 18:
        return None
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def solid_materials(block: str) -> list[str]:
    return MAT_RE.findall(block)


def parse_map(path: Path) -> dict:
    raw = path.read_bytes()
    src = raw.decode("utf-8", errors="replace")
    ents = list(iter_entities(src))
    ent_rows = []
    class_counts = Counter()
    for block in ents:
        kv = top_keys(block)
        cls = kv.get("classname", "?")
        class_counts[cls] += 1
        ent_rows.append({
            "classname": cls,
            "targetname": kv.get("targetname"),
            "origin": kv.get("origin"),
            "angles": kv.get("angles"),
            "model": kv.get("model"),
            "spawnflags": kv.get("spawnflags"),
        })

    # 世界刷：worldspawn 内、entity 之外的 solid。直接按全文 solid 减去实体块内 solid。
    entity_ranges = []
    for m in re.finditer(r"entity\s*\{", src):
        end, block = balanced_block(src, m.end() - 1)
        entity_ranges.append((m.start(), end))
    world_solids = []
    for m in re.finditer(r"solid\s*\{", src):
        s = m.start()
        if any(a <= s < b for a, b in entity_ranges):
            continue
        end, block = balanced_block(src, m.end() - 1)
        world_solids.append((s, end, block))

    mat_counts = Counter()
    world_bbox = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
    brush_rows = []
    for s, end, block in world_solids:
        mats = solid_materials(block)
        for mat in mats:
            mat_counts[mat] += 1
        bb = brush_bbox(block)
        if bb:
            world_bbox[0] = min(world_bbox[0], bb[0])
            world_bbox[1] = max(world_bbox[1], bb[1])
            world_bbox[2] = min(world_bbox[2], bb[2])
            world_bbox[3] = max(world_bbox[3], bb[3])
            world_bbox[4] = min(world_bbox[4], bb[4])
            world_bbox[5] = max(world_bbox[5], bb[5])
            brush_rows.append({"bbox": [round(v, 1) for v in bb], "materials": mats[:3]})
    if world_bbox[0] == 1e9:
        world_bbox = None

    return {
        "map": path.stem,
        "vmf_bytes": len(raw),
        "entities": len(ents),
        "class_counts": dict(sorted(class_counts.items(), key=lambda x: (-x[1], x[0]))),
        "player_starts": [e for e in ent_rows if e["classname"] == "info_player_start"],
        "world_brush_count": len(world_solids),
        "world_bbox": world_bbox,
        "world_materials_top": mat_counts.most_common(35),
        "world_materials_total": sum(mat_counts.values()),
        "func_detail_brushes": sum(1 for e in ent_rows if e["classname"] == "func_detail"),
        "prop_static": sum(1 for e in ent_rows if e["classname"] == "prop_static"),
        "prop_dynamic": sum(1 for e in ent_rows if e["classname"] == "prop_dynamic"),
        "light_entities": sum(1 for e in ent_rows if e["classname"].startswith("light")),
        "weather_entities": [e for e in ent_rows if e["classname"] in ("func_precipitation", "env_wind", "env_tonemap_controller")],
        "sample_props": [e for e in ent_rows if e["classname"] in ("prop_static", "prop_dynamic")][:30],
        "sample_brush": brush_rows[:8],
    }


def main() -> int:
    rows = []
    for name in MAPS:
        path = ROOT / "maps" / "campaign" / f"{name}.vmf"
        if not path.exists():
            rows.append({"map": name, "error": "missing"})
            continue
        rows.append(parse_map(path))
    OUT.write_text(json.dumps({"round": "R242", "mode": "read_only", "maps": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if k not in ("sample_props", "sample_brush")}, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
