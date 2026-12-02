# -*- coding: utf-8 -*-
"""R259：把挡住 area 283 与北踏步的外墙 brush 2090 拆成检修口，并补 111 深上步。

原墙：x -3045.4..-3029.4 / y -460.8..-60.8 / z352..544（world brush id 2090）。
检修口：y -335..-224 / z376..480，宽 111、净高 104；覆盖主台东缘，
玩家可从 z376 屋顶地面经 z388 上步走到 z400 主台。
上步：x -3055..-3022 / y -335..-224 / z376..388，顶面与北踏步同 z388。
墙拆成 4 个 world brush（北段、南段、门楣、门槛），保留 world 密封；
上步放 func_detail，避免新增 VIS 门户。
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
STAGE = Path(r"D:\L4D2_Work\r259_door_step_stage")
SCRATCH_WALL = STAGE / "wall_segments_scratch.vmf"
SCRATCH_STEP = STAGE / "approach_step_scratch.vmf"
OUT = ROOT / "reports" / "r259_cut_wall_step.json"

WALL = (-3045.4, -3029.4, -460.8, -60.8, 352.0, 544.0)
WALL_BOXES = [
    # (名称, x0, x1, y0, y1, z0, z1)
    ("wall_north", -3045.4, -3029.4, -460.8, -335.0, 352.0, 544.0),
    ("wall_south", -3045.4, -3029.4, -224.0, -60.8, 352.0, 544.0),
    ("door_header", -3045.4, -3029.4, -335.0, -224.0, 480.0, 544.0),
    ("door_sill", -3045.4, -3029.4, -335.0, -224.0, 352.0, 376.0),
]
STEP_BOX = ("east_approach_step", -3055.0, -3022.0, -335.0, -224.0, 376.0, 388.0)

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')


def sha(data: bytes) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def block_end(src: str, open_brace: int) -> int:
    """括号配对。"""
    depth = 0
    quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                quote = False
            continue
        if ch == '"':
            quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("括号不配对")


def bbox_of(block: str):
    """从平面求 bbox。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def find_wall(src: str):
    """精确定位 id 2090 墙体。"""
    for match in re.finditer(r"\bsolid\s*\{", src):
        start = match.start()
        end = block_end(src, src.index("{", start))
        bb = bbox_of(src[start:end])
        if bb and all(abs(bb[i] - WALL[i]) < 0.05 for i in range(6)):
            return start, end, src[start:end]
    raise RuntimeError("找不到墙体 brush 2090")


def make_boxes(boxes, path: Path, wall: bool) -> list[str]:
    """生成 brush 并导出 scratch；返回 solid 文本块。"""
    vmf = VMF()
    for item in boxes:
        if wall:
            name, x0, x1, y0, y1, z0, z1 = item
            top_mat, side_mat = "coord2map/city_sidewalk", "coord2map/city_wall_brick"
        else:
            name, x0, x1, y0, y1, z0, z1 = item
            top_mat, side_mat = "concrete/concrete_floor_01", "coord2map/city_facade_concrete"
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), side_mat)
        prism.top.mat = top_mat
        prism.bottom.mat = "TOOLS/TOOLSNODRAW"
        vmf.add_brush(prism)
    STAGE.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        vmf.export(handle)
    text = path.read_text(encoding="utf-8")
    blocks = []
    for match in re.finditer(r"\bsolid\s*\{", text):
        start = match.start()
        end = block_end(text, text.index("{", start))
        blocks.append(text[start:end])
    if len(blocks) != len(boxes):
        raise RuntimeError(f"{path} 生成 {len(blocks)} 个 solid，预期 {len(boxes)}")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """重编号。"""
    def sub(_match):
        value = next_id[0]
        next_id[0] += 1
        return f'"id" "{value}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    """拆墙、加门洞、加实体上步。"""
    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    if "R259_DOOR_STEP" in src:
        raise RuntimeError("VMF 已含 R259 门洞上步，拒绝重复注入")

    start, end, old_block = find_wall(src)
    wall_blocks = make_boxes(WALL_BOXES, SCRATCH_WALL, wall=True)
    step_blocks = make_boxes([STEP_BOX], SCRATCH_STEP, wall=False)
    ids = [990270]
    wall_new = [renumber(block, ids) for block in wall_blocks]
    step_new = renumber(step_blocks[0], ids)
    wall_text = "\n".join(wall_new)

    # 用 4 个 world brush 替换原 1 个墙体 brush，保留 world 密封。
    new_src = src[:start] + wall_text + src[end:]

    # 上步放进 func_detail，插在 world 后、第一个 entity 前。
    func_text = "\n".join([
        "entity",
        "{",
        '\t"id" "990269"',
        '\t"classname" "func_detail"',
        '\t"targetname" "R259_DOOR_STEP"',
        step_new,
        "}",
        "",
    ])
    world = re.search(r"\bworld\s*\{", new_src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(new_src, new_src.index("{", world.start()))
    after_world = re.search(r"^\s*entity\s*\{", new_src[w_end:], re.MULTILINE)
    if not after_world:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + after_world.start()
    new_src = new_src[:insert_at] + func_text + new_src[insert_at:]

    new_raw = new_src.encode("utf-8")
    VMF_PATH.write_bytes(new_raw)

    check = VMF.parse(VMF_PATH)
    funcs = [e for e in check.entities if str(e.get("classname", "")) == "func_detail"]
    if not any(str(e.get("targetname", "")) == "R259_DOOR_STEP" for e in funcs):
        raise RuntimeError("R259 门洞上步 func_detail 注入失败")
    if len(re.findall(r"\bsolid\s*\{", new_src)) != len(re.findall(r"\bsolid\s*\{", src)) + 4:
        raise RuntimeError("solid 数量异常：预期净增 4")

    audit = {
        "round": "R259",
        "map": "skyscraper_c2",
        "change": "cut 111x104 service opening in world wall brush 2090 and add concrete approach step",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "wall_bbox": list(WALL),
        "wall_brush_id": "2090",
        "door_opening": {"x": [-3045.4, -3029.4], "y": [-335.0, -224.0],
                          "z": [376.0, 480.0], "width": 111.0, "height": 104.0},
        "wall_boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]}
                       for n, x0, x1, y0, y1, z0, z1 in WALL_BOXES],
        "step_box": {"name": STEP_BOX[0], "bbox": list(STEP_BOX[1:])},
        "solid_count": len(re.findall(r"\bsolid\s*\{", new_src)),
        "func_detail_count": len(funcs),
        "scratch_wall": str(SCRATCH_WALL),
        "scratch_step": str(SCRATCH_STEP),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
