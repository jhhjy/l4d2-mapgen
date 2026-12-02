# -*- coding: utf-8 -*-
"""R276：给 maze_alone 台面西缘加一段金属挡墙（单变量、字节级插入）。

背景：R275 台面局 BOT3 从 (2127.7,1925.9,192) 走到 (2090.3,1938.6,180)，
越过 x2110 西缘后直落 z0；审计确认台面只有 x2110..2174 / y1792..2048 一条
64 宽走道，东侧有栏杆（5910/5903），西侧完全开放。

改动：只加 1 个 world solid，金属挡墙 metal/metalwall003a：
  x2108..2116 / y1792..2048 / z192..248（56 高，8 厚）
不删不改任何既有 brush/实体，不调用 VMF.save，按字节插入并保留 CRLF。

用法：
  python tool/r276_add_parapet.py --dry-run
  python tool/r276_add_parapet.py --apply
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from srctools import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r276_parapet_insert.json"

SRC_SOLID_ID = 5805  # 同材质的既有墙板，用作格式模板
NEW_SOLID_ID = 7000
NEW_SIDE_IDS = list(range(7001, 7007))
MAT = "metal/metalwall003a"

X0, X1 = 2108.0, 2116.0
Y0, Y1 = 1792.0, 2048.0
Z0, Z1 = 192.0, 248.0


def fmt(v: float) -> str:
    """VMF 里整数不带小数点，便于阅读与对齐。"""
    return str(int(v)) if float(v).is_integer() else str(v)


def find_solid_block(text: str, solid_id: int) -> tuple[int, int]:
    """按 id 找到 solid 块，用大括号配对返回 [start, end) 字节区间。"""
    needle = '"id" "%d"' % solid_id
    i = text.find(needle)
    if i < 0:
        raise RuntimeError(f"找不到 solid {solid_id}")
    start = text.rfind("solid", 0, i)
    if start < 0:
        raise RuntimeError("找不到 solid 起始关键字")
    j = text.find("{", start)
    depth = 0
    k = j
    while k < len(text):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return start, k + 1
        k += 1
    raise RuntimeError("solid 大括号未闭合")


def build_block() -> str:
    """按模板 side 顺序生成 6 面盒体，换行统一 CRLF。"""
    sides = [
        # (plane 三点, uaxis, vaxis)
        ([(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0)], "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        ([(X0, Y1, Z1), (X1, Y1, Z1), (X1, Y0, Z1)], "[1 0 0 0] 0.25", "[0 -1 0 0] 0.25"),
        ([(X0, Y1, Z0), (X1, Y1, Z0), (X1, Y1, Z1)], "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ([(X1, Y0, Z0), (X0, Y0, Z0), (X0, Y0, Z1)], "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ([(X1, Y1, Z0), (X1, Y0, Z0), (X1, Y0, Z1)], "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ([(X0, Y1, Z1), (X0, Y0, Z1), (X0, Y0, Z0)], "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
    ]
    lines = ["solid", "\t{", f'\t\t"id" "{NEW_SOLID_ID}"']
    for idx, (pts, u, v) in enumerate(sides):
        plane = " ".join(f"({fmt(p[0])} {fmt(p[1])} {fmt(p[2])})" for p in pts)
        lines += [
            "\tside",
            "\t{",
            f'\t\t"id" "{NEW_SIDE_IDS[idx]}"',
            f'\t\t"plane" "{plane}"',
            f'\t\t"material" "{MAT}"',
            f'\t\t"uaxis" "{u}"',
            f'\t\t"vaxis" "{v}"',
            '\t\t"rotation" "0"',
            '\t\t"lightmapscale" "16"',
            '\t\t"smoothing_groups" "0"',
            "\t}",
        ]
    lines.append("\t}")
    return "\r\n".join(lines)


def sha_bytes(data: bytes) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """执行 dry-run 或写入。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    raw = VMF_PATH.read_bytes()
    text = raw.decode("utf-8")
    if "\r\n" not in text:
        raise RuntimeError("VMF 不是 CRLF，拒绝插入")
    lf_only = text.count("\n") - text.count("\r\n")

    ids = [int(x) for x in re.findall(r'"id" "(\d+)"', text)]
    used = sorted(set(range(NEW_SOLID_ID, NEW_SIDE_IDS[-1] + 1)) & set(ids))
    if used:
        raise RuntimeError(f"id 冲突：{used}")

    start, end = find_solid_block(text, SRC_SOLID_ID)
    template = text[start:end]

    block = build_block()
    # 插在模板 solid 之后，保持 world 内其它内容原样。
    insert_at = end
    # 模板块后紧跟 CRLF，插入时补一个 CRLF 分隔。
    new_text = text[:insert_at] + "\r\n" + block + text[insert_at:]
    new_raw = new_text.encode("utf-8")

    # 解析校验：solid 数 +1，新 solid bbox 正确，模板仍在。
    vmf = VMF.parse(str(VMF_PATH)) if not args.apply else None
    solids_before = len(vmf.spawn.solids) if vmf is not None else None

    result = {
        "round": "R276",
        "map": "maze_alone",
        "apply": bool(args.apply),
        "before_bytes": len(raw),
        "before_sha256": sha_bytes(raw),
        "after_bytes": len(new_raw),
        "after_sha256": sha_bytes(new_raw),
        "delta_bytes": len(new_raw) - len(raw),
        "crlf_before": text.count("\r\n"),
        "lf_only_before": lf_only,
        "crlf_after": new_text.count("\r\n"),
        "lf_only_after": new_text.count("\n") - new_text.count("\r\n"),
        "solid_id": NEW_SOLID_ID,
        "side_ids": NEW_SIDE_IDS,
        "bbox": [X0, Y0, Z0, X1, Y1, Z1],
        "material": MAT,
        "template_solid": SRC_SOLID_ID,
        "template_block_head": template.splitlines()[0:4],
        "solids_before": solids_before,
    }

    if args.apply:
        VMF_PATH.write_bytes(new_raw)
        check = VMF.parse(str(VMF_PATH))
        solid = next((s for s in check.spawn.solids if s.id == NEW_SOLID_ID), None)
        if solid is None:
            raise RuntimeError("写入后找不到新 solid")
        lo, hi = solid.get_bbox()
        got = [lo.x, lo.y, lo.z, hi.x, hi.y, hi.z]
        if [round(v, 3) for v in got] != [round(v, 3) for v in [X0, Y0, Z0, X1, Y1, Z1]]:
            raise RuntimeError(f"新 solid bbox 不符：{got}")
        if not any(s.id == SRC_SOLID_ID for s in check.spawn.solids):
            raise RuntimeError("模板 solid 丢失")
        result["solids_after"] = len(check.spawn.solids)
        result["bbox_readback"] = got

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
