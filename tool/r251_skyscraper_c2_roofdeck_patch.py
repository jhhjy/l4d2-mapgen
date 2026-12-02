# -*- coding: utf-8 -*-
"""R251：skyscraper_c2 屋顶检修台 + 空调/排风立管 + 补回旧 BSP 井盖。

设计：
- 在出生屋顶西南角 x -3141..-3055 / y -335..-236 / z 376..400 做 24 高混凝土检修台；
- 东侧 12 高踏步、北侧 12 高踏步，均为 12 单位一级，玩家可直接走上去；
- 台面放 1 台 air_conditioner001，另立 1 根带防雨帽的金属排风管；
- 补回旧 BSP 独有 prop_dynamic_override `r128_manhole`，避免重编译静默丢失；
- 全部新几何放进一个 func_detail，避免新增 VIS 门户；不改 NAV/天气/换关。

脚本只改 campaign VMF；正式 BSP 由后续编译生成。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
STAGE = Path(r"D:\L4D2_Work\r251_skyscraper_c2_stage")
SCRATCH = STAGE / "roofdeck_scratch.vmf"
OUT = ROOT / "reports" / "r251_skyscraper_c2_roofdeck_patch.json"

# (名称, x0, x1, y0, y1, z0, z1, 顶面材质, 侧面材质)
BOXES = [
    ("roof_deck", -3141, -3055, -335, -236, 376, 400,
     "concrete/concrete_floor_01", "coord2map/city_facade_concrete"),
    ("east_step", -3067, -3055, -335, -236, 376, 388,
     "concrete/concrete_floor_01", "coord2map/city_facade_concrete"),
    ("north_step", -3141, -3055, -236, -224, 376, 388,
     "concrete/concrete_floor_01", "coord2map/city_facade_concrete"),
    ("vent_stack", -3078, -3062, -310, -294, 400, 480,
     "coord2map/city_metal", "coord2map/city_metal"),
    ("vent_cap", -3082, -3058, -314, -290, 480, 484,
     "coord2map/city_metal", "coord2map/city_metal"),
]

MANHOLE = {
    "classname": "prop_dynamic_override",
    "targetname": "r128_manhole",
    "model": "models/props_street/manhole_cover_surround.mdl",
    "origin": "-2988.000 -110.000 377.000",
    "angles": "0.000 0.000 0.000",
    "solid": "6",
    "spawnflags": "0",
    "rendermode": "0",
}

AC = {
    "classname": "prop_static",
    "targetname": "r251_skyscraper_c2_roof_ac",
    "model": "models/props_urban/air_conditioner001.mdl",
    "origin": "-3117 -282 400",
    "angles": "0 90 0",
    "skin": "0",
    "solid": "6",
    "modelscale": "0.75",
}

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
    """从 6 个 plane 求轴对齐包围盒。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def all_solids(src: str):
    """提取全部 solid 的 bbox/material，用于新增 brush 重叠检查。"""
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
    """提取带 origin 的点实体，用于新增几何避让。"""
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
    """新增 brush 不得与现有实体 solid 体积重叠；允许贴面。"""
    bad = []
    for name, x0, x1, y0, y1, z0, z1, _top, _side in new_boxes:
        for e in existing:
            mats = [m.lower() for m in e["materials"]]
            if mats and all(m.startswith("tools/") for m in mats):
                continue
            ex0, ex1, ey0, ey1, ez0, ez1 = e["bbox"]
            ox = min(x1, ex1) - max(x0, ex0)
            oy = min(y1, ey1) - max(y0, ey0)
            oz = min(z1, ez1) - max(z0, ez0)
            if ox > 0.5 and oy > 0.5 and oz > 0.5:
                bad.append({"new": name, "existing_bbox": list(e["bbox"]), "materials": e["materials"]})
    return bad


def check_entity_overlap(entities, new_boxes):
    """新几何不能压住已有出生/武器/道具等点实体。"""
    risky = ("prop_", "weapon_", "item_", "info_player", "info_director", "env_")
    bad = []
    for name, x0, x1, y0, y1, z0, z1, _top, _side in new_boxes:
        for ent in entities:
            if not ent["classname"].startswith(risky):
                continue
            x, y, z = ent["origin"]
            # 只查实体原点；台面顶 z=400，允许 AC 这类后续新实体。
            if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1 and z0 - 1 <= z <= z1 + 1:
                bad.append({"new": name, "classname": ent["classname"], "origin": [x, y, z],
                            "targetname": ent["targetname"]})
    return bad


def build_scratch():
    """生成 5 个标准 brush，分别设置顶面/侧面材质。"""
    vmf = VMF()
    for name, x0, x1, y0, y1, z0, z1, top_mat, side_mat in BOXES:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), side_mat)
        prism.top.mat = top_mat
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


def entity_block(ent_id: int, values: dict) -> str:
    """生成一个无 brush 的 entity 文本。"""
    lines = ["entity", "{", f'\t"id" "{ent_id}"']
    for k, v in values.items():
        lines.append(f'\t"{k}" "{v}"')
    lines += ["}", ""]
    return "\n".join(lines)


def main() -> int:
    """执行补回、注入、校验与审计。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)

    # 旧 BSP 独有井盖必须先补回，否则重编译会丢失。
    if '"targetname" "r128_manhole"' in src:
        raise RuntimeError("VMF 已含 r128_manhole，拒绝重复补回")

    existing = all_solids(src)
    entities = all_entities(src)
    bad_solid = check_solid_overlap(existing, BOXES)
    if bad_solid:
        raise RuntimeError(f"新增检修台与现有 solid 重叠：{bad_solid[:5]}")
    bad_ent = check_entity_overlap(entities, BOXES)
    if bad_ent:
        raise RuntimeError(f"新增检修台压住点实体：{bad_ent[:5]}")

    scratch = build_scratch()
    solids = extract_solids(scratch)
    ids = [990251]
    new_solids = [renumber(b, ids) for b in solids]
    func_id = 990250
    func_ent = ['entity', '{', f'\t"id" "{func_id}"', '\t"classname" "func_detail"']
    for b in new_solids:
        func_ent.append(b)
    func_ent += ['}', '']
    func_text = "\n".join(func_ent)

    # func_detail 必须插在 world 之后、第一个 entity 之前。
    world = re.search(r"\bworld\s*\{", src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(src, src.index("{", world.start()))
    m = re.search(r"^\s*entity\s*\{", src[w_end:], re.MULTILINE)
    if not m:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + m.start()
    new_src = src[:insert_at] + func_text + src[insert_at:]

    # 补回旧 BSP 井盖 + 新增空调静态道具，都追加到文件末尾。
    tail = ""
    if not new_src.endswith("\n"):
        tail += "\n"
    tail += entity_block(990256, MANHOLE)
    tail += entity_block(990257, AC)
    new_src += tail

    # 基本数量/结构校验。
    if new_src.count('"targetname" "r128_manhole"') != 1:
        raise RuntimeError("r128_manhole 数量异常")
    if new_src.count('"targetname" "r251_skyscraper_c2_roof_ac"') != 1:
        raise RuntimeError("roof_ac 数量异常")
    if new_src.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_src)) != len(re.findall(r"\bsolid\s*\{", src)) + len(BOXES):
        raise RuntimeError("solid 数量异常")

    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    # 用 srctools 回读最终 VMF，确认可解析并统计实体/静态道具。
    check = VMF.parse(VMF_PATH)
    ents = list(check.entities)
    dynamic = [e for e in ents if str(e.get("classname", "")).startswith("prop_dynamic")]
    static = [e for e in ents if str(e.get("classname", "")) == "prop_static"]
    func = [e for e in ents if str(e.get("classname", "")) == "func_detail"]
    if len(dynamic) != 805:
        raise RuntimeError(f"动态道具数量异常: {len(dynamic)}")
    if len(static) != 667:
        raise RuntimeError(f"静态道具数量异常: {len(static)}")

    audit = {
        "round": "R251",
        "map": "skyscraper_c2",
        "change": "roof service deck 24 high + east/north 12-step, one AC, one capped vent stack, restore old-BSP manhole",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "box_count": len(BOXES),
        "boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1], "top_mat": top, "side_mat": side}
                  for n, x0, x1, y0, y1, z0, z1, top, side in BOXES],
        "manhole_restored": MANHOLE,
        "ac_prop": AC,
        "entities": len(ents),
        "dynamic_props": len(dynamic),
        "static_props": len(static),
        "func_detail_entities": len(func),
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
