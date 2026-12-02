# -*- coding: utf-8 -*-
"""R266：maze_c2 中央庭院补 4 级台阶（单点正式改动）。

只做一件事：
在 R249 U 台的中央庭院南侧，补一组 x1880..1960 / y1576..1640 的
4 级混凝土台阶，接到 y1640 的 z32 南横台，解决第 3 名 BOT 沿庭院
直冲南墙后在 z0 卡死的问题。

约束：
- 只用 srctools 生成临时 scratch brush，再把实体文本按字节插入正式 VMF；
- 不用 VMF.save 整文件回写，保留原 LF 行尾与字节增量审计；
- 同时更新 campaign 源与 root 同步副本。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN_VMF = ROOT / "maps" / "campaign" / "maze_c2.vmf"
ROOT_VMF = ROOT / "maps" / "maze_c2.vmf"
STAGE = Path(r"D:\L4D2_Work\r266_maze_c2_stair_stage")
SCRATCH = STAGE / "center_stair_scratch.vmf"
OUT = ROOT / "reports" / "r266_maze_c2_stair_patch.json"

SIDE_MAT = "concrete/cinderwall02"
TOP_MAT = "concrete/concrete_floor_01"

# 4 级台阶：每级 8 高 / 16 深，最上一级与南横台 z32 在 y1640 接缝。
BOXES = [
    ("r266_center_stair_1", 1880, 1960, 1576, 1592, 0, 8),
    ("r266_center_stair_2", 1880, 1960, 1592, 1608, 0, 16),
    ("r266_center_stair_3", 1880, 1960, 1608, 1624, 0, 24),
    ("r266_center_stair_4", 1880, 1960, 1624, 1640, 0, 32),
]

ID_RE = re.compile(r'"id"\s+"([0-9]+)"')
ENTITY_RE = re.compile(r"^\s*entity\s*\{", re.MULTILINE)


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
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


def build_scratch() -> str:
    """用 srctools 生成 4 个标准 brush 的临时 VMF，返回文本。"""
    vmf = VMF()
    for _name, x0, x1, y0, y1, z0, z1 in BOXES:
        prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), SIDE_MAT)
        prism.top.mat = TOP_MAT  # 只把朝上的踏面换成水泥地
        vmf.add_brush(prism)
    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    return SCRATCH.read_text(encoding="utf-8")


def extract_solids(scratch: str) -> list[str]:
    """从 scratch VMF 提取 solid 原文块；数量必须等于 4。"""
    blocks = []
    for m in re.finditer(r"\bsolid\s*\{", scratch):
        start = m.start()
        end = block_end(scratch, scratch.index("{", start))
        blocks.append(scratch[start:end])
    if len(blocks) != len(BOXES):
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 {len(BOXES)}")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """把块内所有 id 重编号到现有最大 id 之后，避免冲突。"""
    def sub(_m: re.Match) -> str:
        val = next_id[0]
        next_id[0] += 1
        return f'"id" "{val}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    """执行字节级插入并输出审计 JSON。"""
    raw = CAMPAIGN_VMF.read_bytes()
    root_raw = ROOT_VMF.read_bytes()
    if raw != root_raw:
        raise RuntimeError("campaign 与 root VMF 不一致，拒绝只改一边")
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    old_crlf = raw.count(b"\r\n")
    old_lf = raw.count(b"\n")
    old_ids = [int(v) for v in ID_RE.findall(src)]
    next_id = [max(old_ids) + 1]

    scratch = build_scratch()
    solids = [renumber(b, next_id) for b in extract_solids(scratch)]
    entity_id = next_id[0]
    next_id[0] += 1

    # 新实体使用 LF，和正式 VMF 的 LF 行尾一致。
    entity_lines = [
        "entity",
        "{",
        f'\t"id" "{entity_id}"',
        '\t"classname" "func_detail"',
    ]
    for block in solids:
        entity_lines.append(block)
    entity_lines += ["}", ""]
    entity_text = "\n".join(entity_lines)

    # 插到 world 结束后的第一个 entity 之前，不动 world 与既有 U 台实体。
    world = re.search(r"\bworld\s*\{", src)
    if not world:
        raise RuntimeError("找不到 world 块")
    w_end = block_end(src, src.index("{", world.start()))
    m = ENTITY_RE.search(src[w_end:])
    if not m:
        raise RuntimeError("world 后找不到 entity 块")
    insert_at = w_end + m.start()
    prefix = src[:insert_at]
    byte_offset = len(prefix.encode("utf-8"))
    new_raw = raw[:byte_offset] + entity_text.encode("utf-8") + raw[byte_offset:]

    # 结构校验：entity/solid/func_detail 数量与行尾必须符合预期。
    new_text = new_raw.decode("utf-8")
    if new_text.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_text)) != len(re.findall(r"\bsolid\s*\{", src)) + len(BOXES):
        raise RuntimeError("solid 数量异常")
    if len(re.findall(r"^\s*entity\s*\{", new_text, re.MULTILINE)) != len(re.findall(r"^\s*entity\s*\{", src, re.MULTILINE)) + 1:
        raise RuntimeError("entity 数量异常")
    new_crlf = new_raw.count(b"\r\n")
    new_lf = new_raw.count(b"\n")
    if new_crlf != old_crlf:
        raise RuntimeError("CRLF 数量发生变化")
    if new_lf - old_lf != entity_text.count("\n"):
        raise RuntimeError("LF 增量与插入文本不一致")

    # 先写 campaign 源，再把同一份字节同步到 root 副本。
    CAMPAIGN_VMF.write_bytes(new_raw)
    ROOT_VMF.write_bytes(new_raw)

    # 重新解析，确认新增实体能被 srctools 读回。
    parsed = VMF.parse(CAMPAIGN_VMF)
    found = [
        e for e in parsed.entities
        if e["classname"] == "func_detail" and len(e.solids) == 4
        and e.get_bbox()[0].x == 1880 and e.get_bbox()[0].y == 1576
    ]
    if len(found) != 1:
        raise RuntimeError("新增 func_detail 未能读回")

    audit = {
        "round": "R266",
        "map": "maze_c2",
        "change": "central courtyard 4-step concrete stair to south rim",
        "old_bytes": len(raw),
        "new_bytes": len(new_raw),
        "delta_bytes": len(new_raw) - len(raw),
        "old_sha256": old_sha,
        "new_sha256": sha(new_raw),
        "line_endings": {
            "old_crlf": old_crlf,
            "old_lf_total": old_lf,
            "old_lf_only": old_lf - old_crlf,
            "new_crlf": new_crlf,
            "new_lf_total": new_lf,
            "new_lf_only": new_lf - new_crlf,
        },
        "boxes": [
            {"name": n, "bbox": [x0, x1, y0, y1, z0, z1]}
            for n, x0, x1, y0, y1, z0, z1 in BOXES
        ],
        "entity_id": entity_id,
        "entity_solid_count": len(solids),
        "inserted_before_first_entity_after_world": True,
        "materials": {"side": SIDE_MAT, "top": TOP_MAT},
        "field_entities": len(parsed.entities),
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
