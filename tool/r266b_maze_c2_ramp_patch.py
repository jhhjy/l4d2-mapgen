# -*- coding: utf-8 -*-
"""R266b：maze_c2 中央庭院改为连续混凝土坡道（单点正式改动）。

背景：4 级 8 高台阶被 vbsp/nav 合并成单个 z16 导航面，地面到台阶形成 16 高跳变连接，
3 个 BOT 全部停在 z0。改为 x1880..1960 / y1580..1640 的连续斜坡：
北端 8 高小坎，南端接 y1640 的 z32 南横台，坡比 30/60（约 26.5°）。
仍只用字节级插入，不整文件回写；同时同步 campaign 与 root 副本。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import Side, Solid, VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
CAMPAIGN_VMF = ROOT / "maps" / "campaign" / "maze_c2.vmf"
ROOT_VMF = ROOT / "maps" / "maze_c2.vmf"
STAGE = Path(r"D:\L4D2_Work\r266_maze_c2_stair_stage")
SCRATCH = STAGE / "center_ramp_scratch.vmf"
OUT = ROOT / "reports" / "r266b_maze_c2_ramp_patch.json"

SIDE_MAT = "concrete/cinderwall02"
TOP_MAT = "concrete/concrete_floor_01"
BOTTOM_MAT = "tools/toolsnodraw"
ID_RE = re.compile(r'"id"\s+"([0-9]+)"')
ENTITY_RE = re.compile(r"^\s*entity\s*\{", re.MULTILINE)

# 坡道参数：北端 y1580 z2，南端 y1640 z32；x 方向 80 宽。
X0, X1 = 1880, 1960
Y0, Y1 = 1580, 1640
Z0 = 0.0
TOP_Z0 = 8.0
TOP_Z1 = 32.0


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始括号配对，返回对应 } 之后的位置。"""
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
    """用 make_prism 建箱体，再把顶面北端顶点改成 z8，形成连续坡道。

    不能直接用 Side.from_plane 拼楔形：实测 VBSP 会把那种 brush 的面绕序判反，
    报 “no visible sides on brush” 并丢弃。make_prism 的箱体绕序正确，
    只改顶面一个顶点即可保持 6 个有效面。
    """
    vmf = VMF()
    prism = vmf.make_prism(Vec(X0, Y0, Z0), Vec(X1, Y1, TOP_Z1), SIDE_MAT)
    prism.top.mat = TOP_MAT
    prism.bottom.mat = BOTTOM_MAT
    # 顶面三个点中，y=Y0 的点改为 z=TOP_Z0；其余保持 z=TOP_Z1。
    top_points = list(prism.top.planes)
    for i, point in enumerate(top_points):
        if abs(point.y - Y0) < 0.001:
            top_points[i] = Vec(point.x, point.y, TOP_Z0)
    prism.top.planes = top_points
    prism.top.reset_uv()
    vmf.add_brush(prism.solid)
    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    return SCRATCH.read_text(encoding="utf-8")

def extract_solids(scratch: str) -> list[str]:
    """从 scratch 提取 solid 原文块；本补丁必须只有一个坡道 brush。"""
    blocks = []
    for m in re.finditer(r"\bsolid\s*\{", scratch):
        start = m.start()
        end = block_end(scratch, scratch.index("{", start))
        blocks.append(scratch[start:end])
    if len(blocks) != 1:
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 1")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """把块内所有 id 重编号到现有最大 id 之后。"""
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

    entity_lines = [
        "entity",
        "{",
        f'\t"id" "{entity_id}"',
        '\t"classname" "func_detail"',
        '\t"targetname" "r266_center_ramp"',
    ]
    for block in solids:
        entity_lines.append(block)
    entity_lines += ["}", ""]
    entity_text = "\n".join(entity_lines)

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

    # 结构校验：新增 1 个 entity、1 个 solid、1 个 func_detail。
    new_text = new_raw.decode("utf-8")
    if new_text.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_text)) != len(re.findall(r"\bsolid\s*\{", src)) + 1:
        raise RuntimeError("solid 数量异常")
    if len(re.findall(r"^\s*entity\s*\{", new_text, re.MULTILINE)) != len(re.findall(r"^\s*entity\s*\{", src, re.MULTILINE)) + 1:
        raise RuntimeError("entity 数量异常")
    new_crlf = new_raw.count(b"\r\n")
    new_lf = new_raw.count(b"\n")
    if new_crlf != old_crlf:
        raise RuntimeError("CRLF 数量发生变化")
    if new_lf - old_lf != entity_text.count("\n"):
        raise RuntimeError("LF 增量与插入文本不一致")

    CAMPAIGN_VMF.write_bytes(new_raw)
    ROOT_VMF.write_bytes(new_raw)

    # 读回确认 targetname 与 solid 数量。
    parsed = VMF.parse(CAMPAIGN_VMF)
    found = [e for e in parsed.entities if e.get("targetname") == "r266_center_ramp"]
    if len(found) != 1 or len(found[0].solids) != 1:
        raise RuntimeError("新增坡道 func_detail 未能读回")

    audit = {
        "round": "R266b",
        "map": "maze_c2",
        "change": "central courtyard 4-step stair replaced by continuous 21.8-degree concrete ramp",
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
        "ramp": {
            "bbox": [X0, X1, Y0, Y1, Z0, TOP_Z1],
            "north_top_z": TOP_Z0,
            "south_top_z": TOP_Z1,
            "run": Y1 - Y0,
            "rise": TOP_Z1 - TOP_Z0,
            "slope_degrees": round(__import__("math").degrees(__import__("math").atan2(TOP_Z1 - TOP_Z0, Y1 - Y0)), 3),
        },
        "entity_id": entity_id,
        "entity_solid_count": 1,
        "materials": {"side": SIDE_MAT, "top": TOP_MAT, "bottom": BOTTOM_MAT},
        "field_entities": len(parsed.entities),
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
