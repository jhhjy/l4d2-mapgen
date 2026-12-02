# -*- coding: utf-8 -*-
"""R257 试验版：把 deck + 三级踏步从 func_detail 移到 worldspawn。

若 NAV 生成只采样世界 brush，这一步应让台面/踏步出现 NAV 面。
只写 campaign/_r257_worlddeck_probe.vmf，不改正式文件。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "_r257_stair_probe.vmf"
DST = ROOT / "maps" / "campaign" / "_r257_worlddeck_probe.vmf"
OUT = ROOT / "reports" / "r257_worlddeck_probe_vmf.json"

PLANE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')

# deck + 三个 step 的 bbox。
TARGETS = [
    ("deck", [-3141, -3055, -335, -236, 376, 400]),
    ("step1", [-3141, -3055, -204, -188, 376, 384]),
    ("step2", [-3141, -3055, -220, -204, 376, 392]),
    ("step3", [-3141, -3055, -236, -220, 376, 400]),
]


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


def main() -> int:
    """移动 brush。"""
    src = SRC.read_text(encoding="utf-8")
    solids = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        b = src[s:e]
        bb = bbox_of(b)
        if bb:
            solids.append({"s": s, "e": e, "bbox": bb, "text": b})
    picked = []
    for name, target in TARGETS:
        hits = [x for x in solids if all(abs(x["bbox"][i] - target[i]) < 0.1 for i in range(6))]
        if len(hits) != 1:
            raise RuntimeError(f"{name} 匹配 {len(hits)} 个")
        picked.append((name, hits[0]))
        print("PICK", name, hits[0]["bbox"])

    # 先从 func_detail 中删除目标 solid。
    spans = sorted([(x["s"], x["e"]) for _, x in picked], reverse=True)
    new_src = src
    for s, e in spans:
        new_src = new_src[:s] + new_src[e:]

    # 找到 worldspawn 实体，在闭合前插入。VMF 里世界块写作 world { ... }。
    world = None
    for m in re.finditer(r"\bworld\s*\{", new_src):
        s = m.start()
        ob = new_src.index("{", s)
        e = block_end(new_src, ob)
        b = new_src[s:e]
        if '"classname" "worldspawn"' in b:
            world = (s, e, b)
            break
    if world is None:
        raise RuntimeError("找不到 worldspawn")
    s, e, b = world
    insert = "\n" + "\n".join(x["text"] for _, x in picked) + "\n"
    new_b = b[:-1] + insert + "}"
    new_src = new_src[:s] + new_b + new_src[e:]

    DST.write_bytes(new_src.encode("utf-8"))
    check = VMF.parse(DST)
    func = [x for x in check.entities if str(x.get("classname", "")) == "func_detail"]
    audit = {
        "round": "R257-worlddeck-probe",
        "src_vmf_bytes": SRC.stat().st_size,
        "src_vmf_sha256": sha(SRC),
        "dst_vmf_bytes": DST.stat().st_size,
        "dst_vmf_sha256": sha(DST),
        "world_brushes": len(check.brushes),
        "func_detail_count": len(func),
        "moved": [{"name": n, "bbox": x["bbox"]} for n, x in picked],
        "dst_vmf": str(DST),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
