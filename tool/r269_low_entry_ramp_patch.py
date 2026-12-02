# -*- coding: utf-8 -*-
"""R269：maze_alone 低区 z0 的 25.8° 长侧坡 + 主坡接桥。

R263 的 37.96° 侧坡只生成 1 个孤立 NAV 面，且把低区西侧走廊吃掉。
本轮按 R263 的 next_action 换成更缓的长坡：低区东侧沿 x 方向从
x=2380（z1）升到 x=2184（z88），坡顶直接贴楼板边缘再由 24 宽接桥进主坡；
坡体不切开 6159 楼板，坡顶 z88 贴楼板底面 z88。

安全约束：
- 只改 maps\\maze_alone.vmf；VMF 用字节级插入，不整文件回写；
- 先备份 VMF/BSP/NAV 与游戏副本到 D 盘；
- 新增一个 func_detail（2 个 solid），不改 world brush、不改实体数量；
- 代码与审计注释均为中文。
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from datetime import datetime
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
NAV_PATH = ROOT / "maps" / "maze_alone.nav"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps")
STAGE = Path(r"D:\L4D2_Work\r269_maze_alone_stage")
SCRATCH = STAGE / "low_entry_scratch.vmf"
OUT = ROOT / "reports" / "r269_low_entry_patch.json"

ID_RE = re.compile(r'"id"\s+"([0-9]+)"')
ENTITY_RE = re.compile(r"^\s*entity\s*\{", re.MULTILINE)

# 低区侧坡：东端 x2380 低 z1，西端 x2184 高 z88；顶部直接贴楼板边缘。
X_LAND0, X_LAND1 = 2184.0, 2200.0
X_RAMP1 = 2380.0
Y0, Y1 = 1628.0, 1688.0
Z_LOW = 1.0
Z_TOP = 88.0

# 主坡接桥：x2160..2184，y1644..1656，顶面严格贴主坡公式。
MAIN_X0, MAIN_X1 = 2110.0, 2174.0
MAIN_Y0, MAIN_Y1 = 1528.0, 1792.0
MAIN_Z0, MAIN_Z1 = 1.0, 192.0
BRIDGE_X0, BRIDGE_X1 = 2160.0, 2184.0
BRIDGE_Y0, BRIDGE_Y1 = 1644.0, 1656.0

SIDE_MAT = "metal/metalfloor001a"
TOP_MAT = "metal/metalfloor001a"
BOTTOM_MAT = "tools/toolsnodraw"


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main_ramp_z(y: float) -> float:
    """主坡 6173 顶面在给定 y 的 z；R261 已用该公式验证。"""
    return MAIN_Z0 + (MAIN_Z1 - MAIN_Z0) * (y - MAIN_Y0) / (MAIN_Y1 - MAIN_Y0)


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
    """生成 2 个 brush：23.9° 长坡、主坡接桥。"""
    vmf = VMF()

    # 1) 23.9° 长坡：x2184..2380，西端 z88、东端 z1；坡顶直接贴楼板边缘，
    #    不再做 x2184..2200 的平顶（平顶会被 6159 楼板压住，NAV 无头部空间）。
    ramp = vmf.make_prism(Vec(X_LAND0, Y0, 0.0), Vec(X_RAMP1, Y1, Z_TOP), SIDE_MAT)
    ramp.top.mat = TOP_MAT
    ramp.bottom.mat = BOTTOM_MAT
    top_points = list(ramp.top.planes)
    for i, point in enumerate(top_points):
        if abs(point.x - X_RAMP1) < 0.001:
            top_points[i] = Vec(point.x, point.y, Z_LOW)
    ramp.top.planes = top_points
    ramp.top.reset_uv()
    vmf.add_brush(ramp.solid)

    # 2) 接桥：x2160..2184，顶面沿 y 与主坡公式一致，宽 24 保证 NAV 面积。
    bridge = vmf.make_prism(Vec(BRIDGE_X0, BRIDGE_Y0, 0.0), Vec(BRIDGE_X1, BRIDGE_Y1, main_ramp_z(BRIDGE_Y1)), SIDE_MAT)
    bridge.top.mat = TOP_MAT
    bridge.bottom.mat = BOTTOM_MAT
    bridge_top = list(bridge.top.planes)
    for i, point in enumerate(bridge_top):
        if abs(point.y - BRIDGE_Y0) < 0.001:
            bridge_top[i] = Vec(point.x, point.y, main_ramp_z(BRIDGE_Y0))
    bridge.top.planes = bridge_top
    bridge.top.reset_uv()
    vmf.add_brush(bridge.solid)

    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    return SCRATCH.read_text(encoding="utf-8")


def extract_solids(scratch: str) -> list[str]:
    """从 scratch 提取 2 个 solid 原文块。"""
    blocks = []
    for m in re.finditer(r"\bsolid\s*\{", scratch):
        start = m.start()
        end = block_end(scratch, scratch.index("{", start))
        blocks.append(scratch[start:end])
    if len(blocks) != 2:
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 2")
    return blocks


def renumber(block: str, next_id: list[int]) -> str:
    """把块内 id 重编号到现有最大 id 之后。"""
    def sub(_m: re.Match) -> str:
        val = next_id[0]
        next_id[0] += 1
        return f'"id" "{val}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    """执行备份、字节级插入、结构校验并输出审计。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r269_maze_alone_low_entry_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    for src, name in (
        (VMF_PATH, "maze_alone_pre.vmf"),
        (BSP_PATH, "maze_alone_pre.bsp"),
        (NAV_PATH, "maze_alone_pre.nav"),
        (GAME / "maze_alone.bsp", "game_pre.bsp"),
        (GAME / "maze_alone.nav", "game_pre.nav"),
    ):
        if src.exists():
            shutil.copy2(src, backup / name)

    raw = VMF_PATH.read_bytes()
    src = raw.decode("utf-8")
    old_sha = sha(raw)
    old_crlf = raw.count(b"\r\n")
    old_lf = raw.count(b"\n")

    # 只读校验：主坡 6173 必须存在且 bbox 与 R261 一致。
    idx6173 = src.find('"id" "6173"')
    if idx6173 < 0:
        raise RuntimeError("找不到 solid 6173")
    ramp_start = src.rfind("\tsolid\r\n\t{", 0, idx6173)
    if ramp_start < 0:
        raise RuntimeError("找不到 solid 6173 的块头")
    ramp_block = src[ramp_start:block_end(src, src.index("{", ramp_start))]
    ramp_id = int(re.search(r'"id"\s+"(\d+)"', ramp_block).group(1))
    if ramp_id != 6173:
        raise RuntimeError(f"主坡 id 不是 6173：{ramp_id}")
    if '"plane" "(2110 1792 192) (2174 1792 192) (2174 1528 1)"' not in ramp_block:
        raise RuntimeError("主坡顶面点与 R261 记录不一致")

    all_ids = [int(x) for x in ID_RE.findall(src)]
    next_id = [max(all_ids) + 1]

    scratch = build_scratch()
    solids = [renumber(b, next_id) for b in extract_solids(scratch)]
    # 给 solid 块统一加一层缩进，并全部转成 CRLF；VMF 可读性和行尾审计都更稳。
    normalised_solids = []
    for block in solids:
        block = block.replace("\r\n", "\n").strip("\n")
        normalised_solids.append("\r\n".join("\t" + line for line in block.split("\n")))
    solids = normalised_solids
    entity_id = next_id[0]
    next_id[0] += 1

    # 新增 func_detail 文本；使用 CRLF，保持根 VMF 的 CRLF 风格。
    entity_lines = [
        "entity",
        "{",
        f'\t"id" "{entity_id}"',
        '\t"classname" "func_detail"',
        '\t"targetname" "r269_low_entry_ramp"',
    ]
    for block in solids:
        entity_lines.append(block)
    entity_lines += ["}", ""]
    entity_text = "\r\n" + "\r\n".join(entity_lines)

    # 插入到 world 结束后的第一个 entity 之前，避免插到 viewsettings。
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
    entity_bytes = entity_text.encode("utf-8")
    new_raw = raw[:byte_offset] + entity_bytes + raw[byte_offset:]

    # 结构校验：1 个新 entity、2 个新 solid、1 个 func_detail。
    new_text = new_raw.decode("utf-8")
    if new_text.count('"classname" "func_detail"') != src.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"\bsolid\s*\{", new_text)) != len(re.findall(r"\bsolid\s*\{", src)) + 2:
        raise RuntimeError("solid 数量异常")
    if len(re.findall(r"^\s*entity\s*\{", new_text, re.MULTILINE)) != len(re.findall(r"^\s*entity\s*\{", src, re.MULTILINE)) + 1:
        raise RuntimeError("entity 数量异常")

    new_crlf = new_raw.count(b"\r\n")
    new_lf = new_raw.count(b"\n")
    inserted_crlf = entity_text.count("\r\n")
    if new_crlf != old_crlf + inserted_crlf:
        raise RuntimeError("CRLF 数量变化不符合插入文本")
    if new_lf != old_lf + entity_text.count("\n"):
        raise RuntimeError("LF 总量变化不符合插入文本")

    # 从新增块中读取 bbox 与材质，做文本级复核；必须用括号配对，不能只匹配到
    # 第一个 side 的闭合括号。
    added_blocks = []
    first_new_id = int(re.search(r'"id"\s+"(\d+)"', solids[0]).group(1))
    for m in re.finditer(r"(?m)^[ \t]*solid\r?\n[ \t]*\{", new_text):
        start = m.start()
        end = block_end(new_text, new_text.index("{", start))
        block = new_text[start:end]
        sm = re.search(r'"id"\s+"(\d+)"', block)
        if sm and int(sm.group(1)) >= first_new_id:
            added_blocks.append(block)
    if len(added_blocks) != 2:
        raise RuntimeError(f"新增 solid 文本块数量异常：{len(added_blocks)}")

    def bbox_of(block: str) -> list[float]:
        pts = []
        for m in re.finditer(r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"', block):
            vals = [float(x) for x in m.groups()]
            pts.extend([(vals[0], vals[1], vals[2]), (vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8])])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]

    bboxes = [bbox_of(b) for b in added_blocks]
    expected = [
        [X_LAND0, Y0, 0.0, X_RAMP1, Y1, Z_TOP],
        [BRIDGE_X0, BRIDGE_Y0, 0.0, BRIDGE_X1, BRIDGE_Y1, main_ramp_z(BRIDGE_Y1)],
    ]
    for bbox, exp in zip(bboxes, expected):
        if any(abs(a - b) > 0.05 for a, b in zip(bbox, exp)):
            raise RuntimeError(f"新增 brush bbox 不匹配：{bbox} != {exp}")

    # 所有文本级校验通过后才落盘；万一 srctools 解析失败，改前备份仍可用。
    VMF_PATH.write_bytes(new_raw)
    parsed = VMF.parse(VMF_PATH)
    found = [e for e in parsed.entities if e.get("targetname") == "r269_low_entry_ramp"]
    if len(found) != 1 or len(found[0].solids) != 2:
        raise RuntimeError(f"新增坡体读回异常：entity={len(found)} solids={len(found[0].solids) if found else 0}")

    audit = {
        "round": "R269",
        "map": "maze_alone",
        "change": "low z0 east 25.8-degree long ramp + 24-wide bridge to main ramp",
        "backup": str(backup),
        "vmf": str(VMF_PATH),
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
            "inserted_crlf": inserted_crlf,
        },
        "entity_id": entity_id,
        "entity_solid_count": 2,
        "solid_ids": [int(re.search(r'"id"\s+"(\d+)"', b).group(1)) for b in solids],
        "side_ramp_bbox": [X_LAND0, Y0, 0.0, X_RAMP1, Y1, Z_TOP],
        "side_ramp_slope_deg": round(math.degrees(math.atan2(Z_TOP - Z_LOW, X_RAMP1 - X_LAND0)), 3),
        "bridge_bbox": [BRIDGE_X0, BRIDGE_Y0, 0.0, BRIDGE_X1, BRIDGE_Y1, round(main_ramp_z(BRIDGE_Y1), 3)],
        "bridge_top_z_at_y1644": round(main_ramp_z(BRIDGE_Y0), 3),
        "bridge_top_z_at_y1656": round(main_ramp_z(BRIDGE_Y1), 3),
        "materials": {"side": SIDE_MAT, "top": TOP_MAT, "bottom": BOTTOM_MAT},
        "field_entities": len(parsed.entities),
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

