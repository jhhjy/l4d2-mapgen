# -*- coding: utf-8 -*-
"""R258：生成手工 NAV KeyValues：5 个台面/踏步面 + 更新 area 283 的 West 连接。

不改正式 NAV；输出 reports/r258_manual_nav.txt，供 nav_merge_mesh 导入探针。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
EXPORT = ROOT / "reports" / "r258_nav_export_all.txt"
DST = ROOT / "reports" / "r258_manual_nav.txt"
OUT = ROOT / "reports" / "r258_manual_nav_gen.json"


def brace_end(s: str, ob: int) -> int:
    """括号配对。"""
    depth = 0; q = False; esc = False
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


def area_block(area_id: int, name: str, x0: float, x1: float, y0: float, y1: float, z: float,
               conns: dict[str, list[int]]) -> str:
    """生成一个 NAV area 的 KeyValues 文本。"""
    def corner(tag: str, x: float, y: float) -> str:
        return (f'\t\t"{tag}"\n\t\t{{\n'
                f'\t\t\t"x"\t\t"{x:.6f}"\n'
                f'\t\t\t"y"\t\t"{y:.6f}"\n'
                f'\t\t\t"z"\t\t"{z:.6f}"\n'
                f'\t\t}}\n')
    out = f'\n\t"{area_id}"\n\t{{\n'
    out += corner("NorthWest", x0, y0)
    out += corner("NorthEast", x1, y0)
    out += corner("SouthWest", x0, y1)
    out += corner("SouthEast", x1, y1)
    for side, ids in conns.items():
        if ids:
            out += f'\t\t"{side}"\n\t\t{{\n'
            for i, target in enumerate(ids):
                out += f'\t\t\t"{i}"\t\t"{target}"\n'
            out += "\t\t}\n"
    out += '\t\t"Attributes"\t\t"0"\n'
    out += '\t\t"SpawnAttributes"\t\t"0"\n'
    out += "\t}\n"
    return out


def main() -> int:
    """生成 KeyValues。"""
    text = EXPORT.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'\n\t"283"\n\t\{', text)
    if not m:
        raise RuntimeError("导出文件里没有 area 283")
    ob = text.index("{", m.start())
    e = brace_end(text, ob)
    block283 = text[m.start():e]
    if '"West"' not in block283:
        # 在 Attributes 前插入 West 连接；283 的东侧是地面连接面 9001。
        block283 = block283.replace(
            '\t\t"Attributes"\t\t"536870912"',
            '\t\t"West"\n\t\t{\n\t\t\t"0"\t\t"9001"\n\t\t}\n\t\t"Attributes"\t\t"536870912"',
        )
    else:
        raise RuntimeError("area 283 已有 West，需人工决定")

    # 连接：9001 地面连接 → 283；step1/2/3/deck 依次相连。
    parts = [block283]
    parts.append(area_block(9001, "ground_connector", -3055, -3025, -204, -188, 376.031,
                            {"East": [283], "West": [9002]}))
    parts.append(area_block(9002, "step1", -3141, -3055, -204, -188, 384.031,
                            {"East": [9001], "North": [9003]}))
    parts.append(area_block(9003, "step2", -3141, -3055, -220, -204, 392.031,
                            {"South": [9002], "North": [9004]}))
    parts.append(area_block(9004, "step3", -3141, -3055, -236, -220, 400.031,
                            {"South": [9003], "North": [9005]}))
    parts.append(area_block(9005, "deck", -3141, -3055, -335, -236, 400.031,
                            {"South": [9004]}))

    out = '"Selected Nav Areas"\n{\n\t"Version"\t\t"1"\n' + "".join(parts) + "}\n"
    DST.write_text(out, encoding="utf-8")
    audit = {
        "round": "R258-manual-nav-gen",
        "dst": str(DST),
        "dst_bytes": DST.stat().st_size,
        "areas": [283, 9001, 9002, 9003, 9004, 9005],
        "deck_bbox": [-3141, -3055, -335, -236, 400.031],
        "connector_bbox": [-3055, -3025, -204, -188, 376.031],
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
