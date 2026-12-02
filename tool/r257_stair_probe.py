# -*- coding: utf-8 -*-
"""R257 试验版：把 north_step 改成三级 8 高 / 16 深踏步。

- 保留 24 高 roof_deck；
- 删除原 north_step 与嵌在台内的 east_step；
- 新增 step1/2/3：z384 / z392 / z400，y -204..-188 / -220..-204 / -236..-220；
- 只写 campaign/_r257_stair_probe.vmf 并 vbsp，不改正式 VMF/BSP。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
DST = ROOT / "maps" / "campaign" / "_r257_stair_probe.vmf"
OUT = ROOT / "reports" / "r257_stair_probe_vmf.json"

PLANE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')

# 从北到南上升：step1 最低，step3 与 deck 同高。
BOXES = [
    ("step1", -3141, -3055, -204, -188, 376, 384),
    ("step2", -3141, -3055, -220, -204, 376, 392),
    ("step3", -3141, -3055, -236, -220, 376, 400),
]
TOP_MAT = "concrete/concrete_floor_01"
SIDE_MAT = "coord2map/city_facade_concrete"


def sha(p: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def block_end(s: str, ob: int) -> int:
    """括号配对。"""
    depth = 0
    q = False
    esc = False
    for i in range(ob, len(s)):
        c = s[i]
        if q:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                q = False
            continue
        if c == '"':
            q = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("括号不配对")


def bbox_of(b: str):
    """6 平面求 bbox。"""
    pl = PLANE.findall(b)
    if len(pl) != 6:
        return None
    pts = [tuple(float(v) for v in q.split()) for tri in pl for q in tri]
    return [min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts)]


def all_solids(src: str):
    """列出所有 solid 的 span 与 bbox。"""
    rows = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        b = src[s:e]
        bb = bbox_of(b)
        if bb:
            rows.append({"s": s, "e": e, "bbox": bb, "text": b})
    return rows


def make_steps() -> str:
    """生成 3 个 step solid 原文。"""
    vmf = VMF()
    for _name, x0, x1, y0, y1, z0, z1 in BOXES:
        p = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), SIDE_MAT)
        p.top.mat = TOP_MAT
        vmf.add_brush(p)
    # 用临时文件导出后提取 solid 文本。
    tmp = ROOT / "maps" / "campaign" / "_r257_stair_scratch.vmf"
    with tmp.open("w", encoding="utf-8", newline="") as f:
        vmf.export(f)
    scratch = tmp.read_text(encoding="utf-8")
    blocks = []
    for m in re.finditer(r"\bsolid\s*\{", scratch):
        s = m.start()
        ob = scratch.index("{", s)
        e = block_end(scratch, ob)
        blocks.append(scratch[s:e])
    if len(blocks) != len(BOXES):
        raise RuntimeError(f"新 step 数量 {len(blocks)}")
    # 重编号，避免与 VMF 冲突。
    next_id = [991000]
    out = []
    for b in blocks:
        def sub(_m):
            v = next_id[0]
            next_id[0] += 1
            return f'"id" "{v}"'
        out.append(ID_RE.sub(sub, b))
    return "\n".join(out)


def main() -> int:
    """生成三级踏步探针 VMF。"""
    src = SRC.read_text(encoding="utf-8")
    solids = all_solids(src)
    old_east = [x for x in solids if all(abs(x["bbox"][i] - [-3067, -3055, -335, -236, 376, 388][i]) < 0.1 for i in range(6))]
    old_north = [x for x in solids if all(abs(x["bbox"][i] - [-3141, -3055, -236, -224, 376, 388][i]) < 0.1 for i in range(6))]
    if len(old_east) != 1 or len(old_north) != 1:
        raise RuntimeError(f"east/north step 匹配异常 {len(old_east)}/{len(old_north)}")

    # 先删掉两个旧踏步；从后往前删，避免偏移。
    spans = sorted([(x["s"], x["e"]) for x in old_east + old_north], reverse=True)
    new_src = src
    for s, e in spans:
        new_src = new_src[:s] + new_src[e:]

    # 找到 func_detail 990250 的实体块，在其闭合括号前插入新 step。
    func_block = None
    for m in re.finditer(r"\bentity\s*\{", new_src):
        s = m.start()
        ob = new_src.index("{", s)
        e = block_end(new_src, ob)
        b = new_src[s:e]
        if '"classname" "func_detail"' in b and '"id" "990250"' in b:
            func_block = (s, e, b)
            break
    if func_block is None:
        raise RuntimeError("找不到 func_detail 990250")
    s, e, b = func_block
    # 在实体最后 } 前插入；b 以 } 结尾。
    insert = "\n" + make_steps() + "\n"
    new_b = b[:-1] + insert + "}"
    new_src = new_src[:s] + new_b + new_src[e:]

    DST.write_bytes(new_src.encode("utf-8"))
    check = VMF.parse(DST)
    ents = list(check.entities)
    func = [x for x in ents if str(x.get("classname", "")) == "func_detail"]
    if len(func) != 37:
        raise RuntimeError(f"func_detail 数量异常 {len(func)}")
    audit = {
        "round": "R257-stair-probe",
        "src_vmf_bytes": SRC.stat().st_size,
        "src_vmf_sha256": sha(SRC),
        "dst_vmf_bytes": DST.stat().st_size,
        "dst_vmf_sha256": sha(DST),
        "boxes": [{"name": n, "bbox": [x0, y0, z0, x1, y1, z1]} for n, x0, x1, y0, y1, z0, z1 in BOXES],
        "removed_east_step": True,
        "removed_north_step": True,
        "dst_vmf": str(DST),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
