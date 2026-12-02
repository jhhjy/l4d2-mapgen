# -*- coding: utf-8 -*-
"""R277：定位 maze_c3 西台北侧三级台阶 solid 的 id 与字节区间（只读）。

输出每个命中 solid 的 id、bbox、UTF-8 字节起止，供后续字节级删除/替换使用。
不改任何文件。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r277_step_solid_locate.json"

TARGETS = [
    (1696.0, 1420.0, 0.0, 1840.0, 1436.0, 8.0),
    (1696.0, 1436.0, 0.0, 1840.0, 1452.0, 16.0),
    (1696.0, 1452.0, 0.0, 1840.0, 1468.0, 24.0),
]
PLANE_RE = re.compile(
    r'"plane"\s+"\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)"'
)
ID_RE = re.compile(r'"id"\s+"(\d+)"')


def brace_match(s: str, open_idx: int) -> int:
    """从 { 位置做起括号配对，返回匹配 } 的索引（不含引号内容）。"""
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
    raise ValueError("括号不配对")


def main() -> int:
    raw = VMF.read_bytes()
    text = raw.decode("utf-8")
    # 记录每个字符的 UTF-8 字节偏移（中文字符在 VMF 中可能出现）
    byte_at = [0] * (len(text) + 1)
    b = 0
    for i, ch in enumerate(text):
        byte_at[i] = b
        b += len(ch.encode("utf-8"))
    byte_at[len(text)] = b

    hits = []
    for m in re.finditer(r"\bsolid\b", text):
        start = m.start()
        br = text.find("{", start)
        if br < 0:
            continue
        end = brace_match(text, br)
        block = text[start:end + 1]
        pts = []
        for pm in PLANE_RE.finditer(block):
            v = [float(x) for x in pm.groups()]
            pts.extend([(v[0], v[1], v[2]), (v[3], v[4], v[5]), (v[6], v[7], v[8])])
        if not pts:
            continue
        bb = [min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts),
              max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts)]
        for t in TARGETS:
            if all(abs(bb[i] - t[i]) < 0.01 for i in range(6)):
                sid = ID_RE.search(block)
                hits.append({
                    "id": int(sid.group(1)) if sid else None,
                    "bbox": [round(v, 2) for v in bb],
                    "char_start": start,
                    "char_end": end + 1,
                    "byte_start": byte_at[start],
                    "byte_end": byte_at[end + 1],
                    "block_bytes": byte_at[end + 1] - byte_at[start],
                })
                break

    # 每个台阶后面紧跟的换行（CRLF）也算进删除区间
    for h in hits:
        seg = raw[h["byte_end"]:h["byte_end"] + 2]
        h["tail_after"] = seg.decode("latin-1")

    result = {"vmf": str(VMF), "vmf_bytes": len(raw), "hits": hits}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
