# -*- coding: utf-8 -*-
"""R277：maze_c3 西台北侧三级台阶 → 一条连续金属坡道（单点正式改动）。

背景：R267/R268 两次 BOT 回归里，台阶被 nav_generate 合并成单个 z12 导航面，
BOT 反复停在西台边缘（y≈1445.94 / 1456.3，z24.03）。R266b 的教训是“只加坡道、
不删台阶”会让台阶顶面仍高于坡面，BOT 依旧走台阶；本轮改成真正的替换：
  1) 字节级删除 3 个台阶 world solid（id 1000008 / 1000015 / 1000022）；
  2) 插入 1 个 func_detail 楔形坡道：x1696..1840 / y1420..1468，
     顶面北端 z0、南端 z24（坡比 24/48≈26.57°），底部 z-8 埋进地面避免零厚度边；
  3) 不调用 VMF.save；保留原文 CRLF/LF 混合行尾，只做字节插入/删除。

输出审计：reports/r277_westdeck_ramp_patch.json
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
ROOT_VMF = ROOT / "maps" / "maze_c3.vmf"
CAMPAIGN_VMF = ROOT / "maps" / "campaign" / "maze_c3.vmf"
STAGE = Path(r"D:\L4D2_Work\r277_maze_c3_ramp_stage")
SCRATCH = STAGE / "westdeck_ramp_scratch.vmf"
OUT = ROOT / "reports" / "r277_westdeck_ramp_patch.json"

# 三个待删除台阶的 bbox（由 r277_step_solid_locate.json 定位）
STEPS = [
    (1696.0, 1420.0, 0.0, 1840.0, 1436.0, 8.0, 1000008),
    (1696.0, 1436.0, 0.0, 1840.0, 1452.0, 16.0, 1000015),
    (1696.0, 1452.0, 0.0, 1840.0, 1468.0, 24.0, 1000022),
]
X0, X1 = 1696, 1840
Y0, Y1 = 1420, 1468
Z_BOTTOM = -8.0
TOP_Z0 = 0.0
TOP_Z1 = 24.0
SIDE_MAT = "metal/metalwall074a"
TOP_MAT = "metal/metalgrate004a"
BOTTOM_MAT = "tools/toolsnodraw"

PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"'
)
ID_RE = re.compile(r'"id"\s+"(\d+)"')


def sha(data: bytes) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def brace_match(s: str, open_idx: int) -> int:
    """花括号配对，返回匹配 } 的索引。"""
    depth = 0
    in_q = False
    esc = False
    for i in range(open_idx, len(s)):
        ch = s[i]
        if in_q:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_q = False
            continue
        if ch == '"':
            in_q = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError("VMF 括号不配对")


def locate_step_blocks(raw: bytes):
    """按 bbox 定位三个台阶 solid 的字节区间，返回 [(start,end,id,bbox)]。"""
    text = raw.decode("utf-8")
    byte_at = [0] * (len(text) + 1)
    b = 0
    for i, ch in enumerate(text):
        byte_at[i] = b
        b += len(ch.encode("utf-8"))
    byte_at[len(text)] = b

    found = {}
    for m in re.finditer(r"\bsolid\b", text):
        start = m.start()
        br = text.find("{", start)
        end = brace_match(text, br)
        block = text[start:end + 1]
        pts = []
        for pm in PLANE_RE.finditer(block):
            v = [float(x) for x in pm.groups()]
            pts.extend([(v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])])
        if not pts:
            continue
        bb = (min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts),
              max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts))
        for sx0, sy0, sz0, sx1, sy1, sz1, sid in STEPS:
            if all(abs(bb[i] - t) < 0.01 for i, t in enumerate((sx0, sy0, sz0, sx1, sy1, sz1))):
                idm = ID_RE.search(block)
                found[sid] = {
                    "id": int(idm.group(1)) if idm else None,
                    "bbox": [round(v, 2) for v in bb],
                    "byte_start": byte_at[start],
                    "byte_end": byte_at[end + 1],
                    "chars": block,
                }
    missing = [s[6] for s in STEPS if s[6] not in found]
    if missing:
        raise RuntimeError(f"未定位到台阶 solid: {missing}")
    return [found[s[6]] for s in STEPS]


def build_ramp_block() -> str:
    """用 make_prism 造箱体，把顶面北端顶点压到 z0，形成连续坡道。"""
    vmf = VMF()
    prism = vmf.make_prism(Vec(X0, Y0, Z_BOTTOM), Vec(X1, Y1, TOP_Z1), SIDE_MAT)
    prism.top.mat = TOP_MAT
    prism.bottom.mat = BOTTOM_MAT
    top_points = list(prism.top.planes)
    changed = 0
    for i, point in enumerate(top_points):
        if abs(point.y - Y0) < 0.001:
            top_points[i] = Vec(point.x, point.y, TOP_Z0)
            changed += 1
    if changed == 0:
        raise RuntimeError("坡道顶面没有找到 y=Y0 的顶点，无法压坡")
    prism.top.planes = top_points
    prism.top.reset_uv()
    vmf.add_brush(prism.solid)
    STAGE.mkdir(parents=True, exist_ok=True)
    with SCRATCH.open("w", encoding="utf-8", newline="\n") as f:
        vmf.export(f)
    scratch = SCRATCH.read_text(encoding="utf-8")
    blocks = []
    for m in re.finditer(r"\bsolid\b", scratch):
        start = m.start()
        end = brace_match(scratch, scratch.find("{", start))
        blocks.append(scratch[start:end + 1])
    if len(blocks) != 1:
        raise RuntimeError(f"scratch 生成 {len(blocks)} 个 solid，预期 1")
    return blocks[0]


def renumber(block: str, next_id: list[int]) -> str:
    """把块内所有 id 重编号到现有最大 id 之后。"""
    def sub(_m: re.Match) -> str:
        val = next_id[0]
        next_id[0] += 1
        return f'"id" "{val}"'
    return ID_RE.sub(sub, block)


def main() -> int:
    raw = ROOT_VMF.read_bytes()
    camp = CAMPAIGN_VMF.read_bytes()
    if raw != camp:
        raise RuntimeError("root 与 campaign VMF 不一致，拒绝只改一边")

    old_sha = sha(raw)
    old_crlf = raw.count(b"\r\n")
    old_lf = raw.count(b"\n")
    text = raw.decode("utf-8")
    all_ids = [int(v) for v in ID_RE.findall(text)]
    next_id = [max(all_ids) + 1]

    steps = locate_step_blocks(raw)
    # 1) 先删三个台阶（区间连续，逐个按字节切片删）
    new_raw = raw
    for s in sorted(steps, key=lambda x: x["byte_start"], reverse=True):
        new_raw = new_raw[:s["byte_start"]] + new_raw[s["byte_end"]:]

    # 2) 在 world 块之后、第一个 entity 之前插入坡道 func_detail
    new_text = new_raw.decode("utf-8")
    world = re.search(r"(?m)^world\s*$", new_text)
    if not world:
        world = re.search(r"\bworld\s*\{", new_text)
    w_open = new_text.find("{", world.start())
    w_end = brace_match(new_text, w_open) + 1
    ent_m = re.search(r"(?m)^entity\s*$", new_text[w_end:]) or re.search(r"\bentity\s*\{", new_text[w_end:])
    if not ent_m:
        raise RuntimeError("world 后找不到 entity 块")
    insert_char = w_end + ent_m.start()

    ramp_block = build_ramp_block()
    ramp_block = renumber(ramp_block, next_id)
    entity_id = next_id[0]
    entity_lines = [
        "entity",
        "{",
        f'\t"id" "{entity_id}"',
        '\t"classname" "func_detail"',
        '\t"targetname" "r277_westdeck_ramp"',
    ]
    entity_lines.append(ramp_block)
    entity_lines += ["}", ""]
    entity_text = "\n".join(entity_lines)
    insert_byte = len(new_text[:insert_char].encode("utf-8"))
    final_raw = new_raw[:insert_byte] + entity_text.encode("utf-8") + new_raw[insert_byte:]

    # 3) 结构校验
    final_text = final_raw.decode("utf-8")
    if len(re.findall(r"\bsolid\b", final_text)) != len(re.findall(r"\bsolid\b", text)) - 3 + 1:
        raise RuntimeError("solid 数量不符合 -3+1")
    if final_text.count('"classname" "func_detail"') != text.count('"classname" "func_detail"') + 1:
        raise RuntimeError("func_detail 数量异常")
    if len(re.findall(r"(?m)^entity\s*$", final_text)) != len(re.findall(r"(?m)^entity\s*$", text)) + 1:
        raise RuntimeError("entity 数量异常")
    new_crlf = final_raw.count(b"\r\n")
    new_lf = final_raw.count(b"\n")
    if new_crlf != old_crlf:
        raise RuntimeError("CRLF 数量发生变化")
    deleted_lf = sum(s["chars"].count("\n") for s in steps)
    expected_lf = old_lf - deleted_lf + entity_text.count("\n")
    if new_lf != expected_lf:
        raise RuntimeError(f"LF 总数异常：{new_lf} != {expected_lf}")

    ROOT_VMF.write_bytes(final_raw)
    CAMPAIGN_VMF.write_bytes(final_raw)

    # 4) srctools 回读校验；任何异常都回滚到改前字节，避免留下半成品
    try:
        parsed = VMF.parse(CAMPAIGN_VMF)
        found = [e for e in parsed.entities if e.get("targetname") == "r277_westdeck_ramp"]
        if len(found) != 1 or len(found[0].solids) != 1:
            raise RuntimeError("新增坡道 func_detail 未能读回")
        solid = found[0].solids[0]
        # srctools 的 Solid 用 get_bbox() 返回 (min, max)，不要假设有 faces 属性
        bb_min, bb_max = solid.get_bbox()
        bb = [bb_min.x, bb_min.y, bb_min.z, bb_max.x, bb_max.y, bb_max.z]
    except Exception:
        ROOT_VMF.write_bytes(raw)
        CAMPAIGN_VMF.write_bytes(raw)
        raise

    audit = {
        "round": "R277",
        "map": "maze_c3",
        "change": "west deck north 3-step stair replaced by continuous metal ramp",
        "old_bytes": len(raw),
        "new_bytes": len(final_raw),
        "delta_bytes": len(final_raw) - len(raw),
        "old_sha256": old_sha,
        "new_sha256": sha(final_raw),
        "line_endings": {
            "old_crlf": old_crlf,
            "old_lf_total": old_lf,
            "old_lf_only": old_lf - old_crlf,
            "new_crlf": new_crlf,
            "new_lf_total": new_lf,
            "new_lf_only": new_lf - new_crlf,
            "deleted_lf": deleted_lf,
            "inserted_lf": entity_text.count("\n"),
        },
        "deleted_steps": [
            {"id": s["id"], "bbox": s["bbox"], "bytes": s["byte_end"] - s["byte_start"]}
            for s in steps
        ],
        "ramp": {
            "entity_id": entity_id,
            "bbox": [round(v, 2) for v in bb],
            "north_top_z": TOP_Z0,
            "south_top_z": TOP_Z1,
            "run": Y1 - Y0,
            "rise": TOP_Z1 - TOP_Z0,
            "slope_degrees": round(math.degrees(math.atan2(TOP_Z1 - TOP_Z0, Y1 - Y0)), 3),
            "materials": {"side": SIDE_MAT, "top": TOP_MAT, "bottom": BOTTOM_MAT},
        },
        "entity_count_after": len(parsed.entities),
        "scratch_vmf": str(SCRATCH),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
