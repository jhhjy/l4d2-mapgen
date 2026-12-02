# -*- coding: utf-8 -*-
"""R259：在 skyscraper_c2 屋顶北踏步东侧补 33 宽、12 高混凝土上步。

物理事实：
- 现有北踏步 x -3141..-3055 / y -236..-224 / 顶面 z388；
- area 283 西缘 x=-3025；
- 两者之间原本有 30 单位宽空档，NAV 无法从 area 283 接到踏步。
本脚本新增 x -3055..-3022 / y -236..-224 / z376..388 的实体上步，
顶面与北踏步同为 z388，东侧与 area 283 重叠 3 单位，便于 NAV 连接。
只改 campaign VMF；随后单图编译 VBSP/VVIS/VRAD。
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
STAGE = Path(r"D:\L4D2_Work\r259_approach_step_stage")
SCRATCH = STAGE / "approach_step_scratch.vmf"
OUT = ROOT / "reports" / "r259_add_approach_step.json"

BOXES = [
    ("east_approach_step", -3055, -3022, -236, -224, 376, 388,
     "concrete/concrete_floor_01", "coord2map/city_facade_concrete"),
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


def bbox_of(block: str) -> tuple[float, ...] | None:
    """从 6 个 plane 求轴对齐包围盒。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def all_solids(src: str) -> list[dict]:
    """提取全部 solid 的 bbox/material，用于新增 brush 重叠检查。"""
    rows = []
    for match in re.finditer(r"\bsolid\s*\{", src):
        start = match.start()
        open_brace = src.index("{", start)
        end = block_end(src, open_brace)
        block = src[start:end]
        bbox = bbox_of(block)
        if bbox:
            rows.append({"bbox": bbox, "materials": MAT_RE.findall(block)})
    return rows


def check_overlap(existing: list[dict], boxes: list[tuple]) -> list[dict]:
    """新增 brush 不得与现有实体 solid 体积重叠；允许贴面。"""
    bad = []
    for name, x0, x1, y0, y1, z0, z1, _top, _side in boxes:
        for entry in existing:
            mats = [m.lower() for m in entry["materials"]]
            if mats and all(m.startswith("tools/") for m in mats):
                continue
            ex0, ex1, ey0, ey1, ez0, ez1 = entry["bbox"]
            ox = min(x1, ex1) - max(x0, ex0)
            oy = min(y1, ey1) - max(y0, ey0)
            oz = min(z1, ez1) - max(z0, ez0)
            if ox > 0.5 and oy > 0.5 and oz > 0.5:
                bad.append({"new": name, "existing_bbox": list(entry["bbox"]),
                            "materials": entry["materials"]})
    return bad


def build_scratch() -> str:
    """生成 1 个标准 brush，顶面/侧面分开设材质。"""
    vmf = VMF()
    for _name, x0, x1, y0, y1, z0, z1, top_mat, side_mat in BOXES:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), side_mat)
        prism.top.mat = top_mat
        vmf.add_brush(prism)
    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="") as handle:
        vmf.export(handle)
    return SCRATCH.read_text(encoding="utf-8")


def extract_solids(scratch: str) -> list[str]:
    """从 scratch VMF 提取 solid 原文。"""
    blocks = []
    for match in re.finditer(r"\bsolid\s*\{", scratch):
        start = match.start()
        open_brace = scratch.index("{", start)
        end = block_end(scratch, open_brace)
        blocks.append(scratch[start:end])
    if len(blocks) != len(BOXES):
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 {len(BOXES)}")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """把块内 id 重编号，避免与现有 VMF 冲突。"""
    def sub(_match):
        value = next_id[0]
        next_id[0] += 1
        return f'"id" "{value}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    """执行 VMF 补丁、重叠审计与回读校验。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)

    if "R259_APPROACH_STEP" in src:
        raise RuntimeError("VMF 已含 R259 上步，拒绝重复注入")

    existing = all_solids(src)
    bad = check_overlap(existing, BOXES)
    if bad:
        raise RuntimeError(f"新增上步与现有 solid 重叠：{bad[:5]}")

    scratch = build_scratch()
    solids = extract_solids(scratch)
    ids = [990262]
    new_solid = renumber(solids[0], ids)
    func_id = 990261
    func_text = "\n".join([
        "entity",
        "{",
        f'\t"id" "{func_id}"',
        '\t"classname" "func_detail"',
        '\t"targetname" "R259_APPROACH_STEP"',
        new_solid,
        "}",
        "",
    ])

    # func_detail 必须插在 world 之后、第一个 entity 之前。
    world = re.search(r"\bworld\s*\{", src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(src, src.index("{", world.start()))
    after_world = re.search(r"^\s*entity\s*\{", src[w_end:], re.MULTILINE)
    if not after_world:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + after_world.start()
    new_src = src[:insert_at] + func_text + src[insert_at:]
    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    check = VMF.parse(VMF_PATH)
    solids_after = len(re.findall(r"\bsolid\s*\{", new_src))
    if solids_after != len(re.findall(r"\bsolid\s*\{", src)) + 1:
        raise RuntimeError("solid 数量异常")
    funcs = [e for e in check.entities if str(e.get("classname", "")) == "func_detail"]
    if not any(str(e.get("targetname", "")) == "R259_APPROACH_STEP" for e in funcs):
        raise RuntimeError("R259 上步 func_detail 注入失败")

    audit = {
        "round": "R259",
        "map": "skyscraper_c2",
        "change": "33-wide 12-high concrete approach step at roof north step east side",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "box_count": len(BOXES),
        "boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1],
                   "top_mat": top, "side_mat": side}
                  for n, x0, x1, y0, y1, z0, z1, top, side in BOXES],
        "solid_overlap_check": "pass",
        "solid_count": solids_after,
        "func_detail_count": len(funcs),
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
