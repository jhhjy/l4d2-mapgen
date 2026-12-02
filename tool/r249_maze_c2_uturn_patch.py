# -*- coding: utf-8 -*-
"""R249：maze_c2 中央直线路线 U 型折返高台（单点改动）。

只做一件事：
在 x1760..2080 / y1360..1784 的中央开阔段，加一座 32 单位高的
U 形混凝土检修高台（三面环台 + 四角台阶），把原来的直线通道改成
“上台阶 -> 沿 U 形台面折返 -> 下台阶”的立体路线。

实现方式：
- 17 个轴对齐 brush 放进一个 func_detail 实体，避免新增 VIS 门户；
- 台阶 4 级、每级 8 单位高、16 单位深，符合 Source 玩家自动上台阶；
- 台面顶面用 concrete/concrete_floor_01，侧面用 concrete/cinderwall02；
- 不改实体、NAV、天气、海面、雾、换关逻辑。

本脚本只改 VMF；BSP 编译在独立步骤执行。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c2.vmf"
STAGE = Path(r"D:\L4D2_Work\r249_maze_c2_stage")
SCRATCH = STAGE / "uturn_scratch.vmf"
OUT = ROOT / "reports" / "r249_maze_c2_uturn_patch_campaign.json"

SIDE_MAT = "concrete/cinderwall02"
TOP_MAT = "concrete/concrete_floor_01"

# (名称, x0, x1, y0, y1, z0, z1)
# U 形台身：西腿、南横台、东腿；中心庭院保持 z=0 地面。
BOXES = [
    ("west_leg", 1760, 1840, 1424, 1640, 0, 32),
    ("south_rim", 1760, 2080, 1640, 1720, 0, 32),
    ("east_leg", 2000, 2080, 1424, 1640, 0, 32),
    # 北侧上台阶：4 级，从 z=8 爬到 z=32。
    ("west_north_step_1", 1760, 1840, 1360, 1376, 0, 8),
    ("west_north_step_2", 1760, 1840, 1376, 1392, 0, 16),
    ("west_north_step_3", 1760, 1840, 1392, 1408, 0, 24),
    ("west_north_step_4", 1760, 1840, 1408, 1424, 0, 32),
    ("east_north_step_1", 2000, 2080, 1360, 1376, 0, 8),
    ("east_north_step_2", 2000, 2080, 1376, 1392, 0, 16),
    ("east_north_step_3", 2000, 2080, 1392, 1408, 0, 24),
    ("east_north_step_4", 2000, 2080, 1408, 1424, 0, 32),
    # 南侧下台阶：从 z=32 降到 z=0，向南延伸 64。
    ("west_south_step_1", 1760, 1840, 1720, 1736, 0, 24),
    ("west_south_step_2", 1760, 1840, 1736, 1752, 0, 16),
    ("west_south_step_3", 1760, 1840, 1752, 1768, 0, 8),
    ("east_south_step_1", 2000, 2080, 1720, 1736, 0, 24),
    ("east_south_step_2", 2000, 2080, 1736, 1752, 0, 16),
    ("east_south_step_3", 2000, 2080, 1752, 1768, 0, 8),
]

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')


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


def check_overlap(existing, new_boxes):
    """新增 brush 不得与现有非工具 solid 体积重叠；允许仅贴地。"""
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


def build_scratch():
    """用 srctools 生成 17 个标准 brush，并保存到 staging。"""
    vmf = VMF()
    for name, x0, x1, y0, y1, z0, z1 in BOXES:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), SIDE_MAT)
        prism.top.mat = TOP_MAT  # 只把朝上的台面换成水泥地材质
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
    def sub(m):
        val = next_id[0]
        next_id[0] += 1
        return f'"id" "{val}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    existing = all_solids(src)
    bad = check_overlap(existing, BOXES)
    if bad:
        raise RuntimeError(f"新增高台与现有 solid 重叠：{bad[:5]}")

    scratch = build_scratch()
    solids = extract_solids(scratch)
    ids = [1000000]  # 实体 id；后续 solid/side 顺序递增
    entity_id = ids[0]
    ids[0] += 1
    new_solids = [renumber(b, ids) for b in solids]

    ent = ['entity', '{', f'\t"id" "{entity_id}"', '\t"classname" "func_detail"']
    for b in new_solids:
        ent.append(b)
    ent += ['}', '']
    entity_text = "\n".join(ent)

    # 插到 world 结束后的第一个 entity 前面，保持世界块不动。
    world = re.search(r"\bworld\s*\{", src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(src, src.index("{", world.start()))
    m = re.search(r"^\s*entity\s*\{", src[w_end:], re.MULTILINE)
    if not m:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + m.start()
    new_src = src[:insert_at] + entity_text + src[insert_at:]

    # 基本结构校验：新增 func_detail 数量、brush 数、原实体数未变。
    if new_src.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_src)) != len(re.findall(r"\bsolid\s*\{", src)) + len(BOXES):
        raise RuntimeError("solid 数量异常")
    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    audit = {
        "round": "R249",
        "map": "maze_c2",
        "change": "central U-shaped raised concrete inspection platform with four corner stairs",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "box_count": len(BOXES),
        "boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]} for n, x0, x1, y0, y1, z0, z1 in BOXES],
        "materials": {"side": SIDE_MAT, "top": TOP_MAT},
        "overlap_check": "pass",
        "inserted_before_first_entity": True,
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
