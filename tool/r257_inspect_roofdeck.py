# -*- coding: utf-8 -*-
"""R257：只读检查 skyscraper_c2 屋顶检修台的 brush 实际包围盒。

目的：
1. 核对 R251 的 roof_deck / east_step / north_step 是否真的互相重叠；
2. 输出当前 NAV 头部 bsp_size，确认旧 NAV 与正式 BSP 不匹配；
3. 全程只读，不写 VMF/BSP/NAV。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
NAV = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2.nav")
OUT = ROOT / "reports" / "r257_roofdeck_inspect.json"

PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
ID_RE = re.compile(r'"id" "([0-9]+)"')
CLASS_RE = re.compile(r'"classname" "([^"]+)"')


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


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
    """从 6 个 plane 求轴对齐包围盒；非轴对齐返回 None。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return [min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts)]


def find_entity_block(src: str, ent_id: str):
    """按 id 查找顶层 entity 原文块。"""
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        if re.search(r'"id" "' + re.escape(ent_id) + r'"', block):
            return block
    return None


def main() -> int:
    """输出 5 个新 brush 的 bbox、重叠关系和 NAV 头。"""
    raw = VMF.read_bytes()
    src = raw.decode("utf-8")
    ent = find_entity_block(src, "990250")
    if not ent:
        raise RuntimeError("未找到 R251 func_detail id 990250")

    solids = []
    for m in re.finditer(r"\bsolid\s*\{", ent):
        s = m.start()
        ob = ent.index("{", s)
        e = block_end(ent, ob)
        block = ent[s:e]
        bb = bbox_of(block)
        sid = ID_RE.search(block)
        mats = MAT_RE.findall(block)
        solids.append({
            "id": sid.group(1) if sid else "",
            "bbox": bb,
            "materials": mats,
            "raw_bytes": len(block),
        })

    # 计算两两体积重叠，正体积即表示两个 brush 占据同一空间。
    overlaps = []
    for i in range(len(solids)):
        for j in range(i + 1, len(solids)):
            a, b = solids[i]["bbox"], solids[j]["bbox"]
            if not a or not b:
                continue
            ox = min(a[1], b[1]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[2], b[2])
            oz = min(a[5], b[5]) - max(a[4], b[4])
            if ox > 0.5 and oy > 0.5 and oz > 0.5:
                overlaps.append({
                    "a": solids[i]["id"], "b": solids[j]["id"],
                    "overlap_xyz": [ox, oy, oz],
                    "a_bbox": a, "b_bbox": b,
                })

    nav = bytearray(NAV.read_bytes())
    nav_size = struct.unpack_from("<I", nav, 12)[0]
    bsp_size = BSP.stat().st_size
    result = {
        "vmf_bytes": len(raw),
        "vmf_sha256": sha(VMF),
        "bsp_bytes": bsp_size,
        "bsp_sha256": sha(BSP),
        "nav_bytes": len(nav),
        "nav_sha256": sha(NAV),
        "nav_header_bsp_size": nav_size,
        "nav_matches_bsp": nav_size == bsp_size,
        "func_detail_id": "990250",
        "solids": solids,
        "overlaps": overlaps,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
