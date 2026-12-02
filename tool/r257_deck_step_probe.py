# -*- coding: utf-8 -*-
"""R257 试验版：把 north_step 深度从 12 扩到 32，检查 NAV 能否覆盖台面。

只生成 `maps/campaign/_r257_step_probe.vmf` 与对应 vbsp，不改正式 VMF/BSP。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
DST = ROOT / "maps" / "campaign" / "_r257_step_probe.vmf"
OUT = ROOT / "reports" / "r257_step_probe_vmf.json"

PLANE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
AC_TARGET = '"targetname" "r251_skyscraper_c2_roof_ac"'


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
    """6 平面求包围盒。"""
    pl = PLANE.findall(b)
    if len(pl) != 6:
        return None
    pts = [tuple(float(v) for v in q.split()) for tri in pl for q in tri]
    return [min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts)]


def main() -> int:
    """生成加深踏步的探针 VMF。"""
    src = SRC.read_text(encoding="utf-8")
    target = [-3141.0, -3055.0, -236.0, -224.0, 376.0, 388.0]
    matches = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        b = src[s:e]
        bb = bbox_of(b)
        if bb and all(abs(bb[i] - target[i]) < 0.1 for i in range(6)):
            matches.append((s, e, b))
    if len(matches) != 1:
        raise RuntimeError(f"north_step 匹配 {len(matches)} 个，预期 1")

    s, e, block = matches[0]
    if "-224" not in block:
        raise RuntimeError("north_step 块内找不到 -224")
    new_block = block.replace("-224", "-204")
    new_src = src[:s] + new_block + src[e:]

    # 不删空调：先只验证踏步深度；若仍无台面 NAV，再单独验证空调碰撞。
    DST.write_bytes(new_src.encode("utf-8"))
    new_bb = bbox_of(new_block)
    audit = {
        "round": "R257-step-probe",
        "src_vmf_bytes": SRC.stat().st_size,
        "src_vmf_sha256": sha(SRC),
        "dst_vmf_bytes": DST.stat().st_size,
        "dst_vmf_sha256": sha(DST),
        "old_north_step_bbox": target,
        "new_north_step_bbox": new_bb,
        "ac_kept": True,
        "dst_vmf": str(DST),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
