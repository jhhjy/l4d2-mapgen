# -*- coding: utf-8 -*-
"""R250：maze_c3 中央“错位折返 + 低矮侧台”单点几何改动。

设计意图（不照搬 R249 的 U 型高台）：
- 选在 y1420..1646 的净空带：北侧武器簇在 y1408、南侧静态杂草在 y1664，
  低台正好落在两排实体之间，不压武器、不压道具、不压中央 1825..2015 柱；
- 西台 24 高、东台 16 高、中央低桥 12 高，左右错位；
- 全部低于普通墙高，不是封闭 U 形，主路 x=1920 仍可直行并跨过 12 高低桥；
- 14 个轴对齐 brush 放进一个 func_detail，避免新增 VIS 门户；
- 台阶每级 6/8 单位高、16 单位深，符合 Source 玩家自动上台阶；
- 台面用 metal/metalgrate004a（与现有金属地面区分），侧面用
  metal/metalwall074a（与现有墙体一致）。

只改 campaign VMF；不改实体、NAV、天气、雾、换关逻辑。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
STAGE = Path(r"D:\L4D2_Work\r250_maze_c3_stage")
SCRATCH = STAGE / "lowdeck_scratch.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_lowdeck_patch_campaign.json"

SIDE_MAT = "metal/metalwall074a"
TOP_MAT = "metal/metalgrate004a"

# (名称, x0, x1, y0, y1, z0, z1)
# 西台 24 高；东台 16 高；中央低桥 12 高；全部落在 y1420..1646 净空带。
BOXES = [
    ("west_deck", 1696, 1840, 1468, 1600, 0, 24),
    ("west_north_step_1", 1696, 1840, 1420, 1436, 0, 8),
    ("west_north_step_2", 1696, 1840, 1436, 1452, 0, 16),
    ("west_north_step_3", 1696, 1840, 1452, 1468, 0, 24),
    ("west_south_step_1", 1696, 1840, 1600, 1616, 0, 16),
    ("west_south_step_2", 1696, 1840, 1616, 1632, 0, 8),
    ("east_deck", 2000, 2080, 1490, 1630, 0, 16),
    ("east_north_step_1", 2000, 2080, 1458, 1474, 0, 8),
    ("east_north_step_2", 2000, 2080, 1474, 1490, 0, 16),
    ("east_south_step_1", 2000, 2080, 1630, 1646, 0, 8),
    ("center_north_step_1", 1840, 2000, 1484, 1492, 0, 6),
    ("center_north_step_2", 1840, 2000, 1492, 1500, 0, 12),
    ("center_bridge", 1840, 2000, 1500, 1580, 0, 12),
    ("center_south_step_1", 1840, 2000, 1580, 1588, 0, 6),
]

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')
CLASS_RE = re.compile(r'"classname" "([^"]+)"')
ORIGIN_RE = re.compile(r'"origin" "([^"]+)"')
TARGET_RE = re.compile(r'"targetname" "([^"]+)"')


def sha(data: bytes) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对，返回对应 } 之后的位置。"""
    depth = 0
    in_quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if in_quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_quote = False
            continue
        if ch == '"':
            in_quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("VMF 括号不配对")


def bbox_of(block: str):
    """从 6 个 plane 求轴对齐包围盒；非 6 面返回 None。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def all_solids(src: str):
    """提取整张 VMF 的全部 solid 块，用于检查新增 brush 是否重叠。"""
    rows = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        bb = bbox_of(block)
        mats = MAT_RE.findall(block)
        if bb:
            rows.append({"bbox": bb, "materials": mats})
    return rows


def all_entities(src: str):
    """提取所有实体块里的 classname/origin/targetname，用于落点避让。"""
    rows = []
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        cls = CLASS_RE.search(block)
        org = ORIGIN_RE.search(block)
        tgt = TARGET_RE.search(block)
        if org:
            try:
                x, y, z = (float(v) for v in org.group(1).split())
            except ValueError:
                continue
            rows.append({
                "classname": cls.group(1) if cls else "",
                "origin": (x, y, z),
                "targetname": tgt.group(1) if tgt else "",
            })
    return rows


def check_solid_overlap(existing, new_boxes):
    """新增 brush 不得与现有非工具 solid 体积重叠；允许仅贴面。"""
    bad = []
    for name, x0, x1, y0, y1, z0, z1 in new_boxes:
        for e in existing:
            mats = [m.lower() for m in e["materials"]]
            if any(m.startswith("tools/") for m in mats):
                continue
            ex0, ex1, ey0, ey1, ez0, ez1 = e["bbox"]
            ox = min(x1, ex1) - max(x0, ex0)
            oy = min(y1, ey1) - max(y0, ey0)
            oz = min(z1, ez1) - max(z0, ez0)
            if ox > 0.5 and oy > 0.5 and oz > 0.5:
                bad.append({"new": name, "existing_bbox": list(e["bbox"]), "materials": e["materials"]})
    return bad


def check_entity_overlap(entities, new_boxes):
    """新增实体落点不得压在武器/道具/出生点等点实体上。"""
    risky = ("prop_", "weapon_", "item_", "info_player", "info_director", "env_")
    bad = []
    for name, x0, x1, y0, y1, z0, z1 in new_boxes:
        for ent in entities:
            if not ent["classname"].startswith(risky):
                continue
            x, y, z = ent["origin"]
            if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1 and z0 - 1 <= z <= z1 + 1:
                bad.append({"new": name, "classname": ent["classname"], "origin": [x, y, z],
                            "targetname": ent["targetname"]})
    return bad


def build_scratch():
    """用 srctools 生成 14 个标准 brush，并保存到 D 盘 staging。"""
    vmf = VMF()
    for name, x0, x1, y0, y1, z0, z1 in BOXES:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), SIDE_MAT)
        prism.top.mat = TOP_MAT  # 只把朝上的台面换成格栅钢板
        vmf.add_brush(prism)
    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="") as f:
        vmf.export(f)
    return SCRATCH.read_text(encoding="utf-8")


def extract_solids(scratch: str):
    """从 scratch VMF 提取 solid 原文。"""
    blocks = []
    for m in re.finditer(r"\bsolid\s*\{", scratch):
        s = m.start()
        ob = scratch.index("{", s)
        e = block_end(scratch, ob)
        blocks.append(scratch[s:e])
    if len(blocks) != len(BOXES):
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 {len(BOXES)}")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """把块内所有 id 重编号，避免与现有 VMF 冲突。"""
    def sub(_m):
        val = next_id[0]
        next_id[0] += 1
        return f'"id" "{val}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    """注入 func_detail 并写审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    existing = all_solids(src)
    entities = all_entities(src)
    bad_solid = check_solid_overlap(existing, BOXES)
    if bad_solid:
        raise RuntimeError(f"新增低台与现有 solid 重叠：{bad_solid[:5]}")
    bad_ent = check_entity_overlap(entities, BOXES)
    if bad_ent:
        raise RuntimeError(f"新增低台压住点实体：{bad_ent[:5]}")

    scratch = build_scratch()
    solids = extract_solids(scratch)
    ids = [1000000]
    entity_id = ids[0]
    ids[0] += 1
    new_solids = [renumber(b, ids) for b in solids]

    ent = ['entity', '{', f'\t"id" "{entity_id}"', '\t"classname" "func_detail"']
    for b in new_solids:
        ent.append(b)
    ent += ['}', '']
    entity_text = "\n".join(ent)

    world = re.search(r"\bworld\s*\{", src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(src, src.index("{", world.start()))
    m = re.search(r"^\s*entity\s*\{", src[w_end:], re.MULTILINE)
    if not m:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + m.start()
    new_src = src[:insert_at] + entity_text + src[insert_at:]

    if new_src.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_src)) != len(re.findall(r"\bsolid\s*\{", src)) + len(BOXES):
        raise RuntimeError("solid 数量异常")
    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    audit = {
        "round": "R250",
        "map": "maze_c3",
        "change": "staggered low inspection decks + center low bridge, west24/east16/center12, 14 func_detail brushes",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "box_count": len(BOXES),
        "boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]} for n, x0, x1, y0, y1, z0, z1 in BOXES],
        "materials": {"side": SIDE_MAT, "top": TOP_MAT},
        "solid_overlap_check": "pass",
        "entity_overlap_check": "pass",
        "inserted_before_first_entity": True,
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
