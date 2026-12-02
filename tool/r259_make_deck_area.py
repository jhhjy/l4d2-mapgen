# -*- coding: utf-8 -*-
"""R259：只补 z400 主台 NAV 面，接到引擎自动生成的 z388 踏步面 3086。

引擎 nav_generate 已生成 area 283→z388 的路径（ground→step count=4），
但没有生成 z400 主台面；这里只导入一个与实体主台完全重合的 NAV 面，
南侧连 3086，避免再碰 area 283。
"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
DST = ROOT / "reports" / "r259_manual_deck.txt"


def corner(tag: str, x: float, y: float, z: float) -> str:
    """生成一个 NAV 角点。"""
    return (
        f'\t\t"{tag}"\n\t\t{{\n'
        f'\t\t\t"x"\t\t"{x:.6f}"\n'
        f'\t\t\t"y"\t\t"{y:.6f}"\n'
        f'\t\t\t"z"\t\t"{z:.6f}"\n'
        f'\t\t}}\n'
    )


text = (
    '"Selected Nav Areas"\n{\n\t"Version"\t\t"1"\n'
    '\n\t"10650"\n\t{\n'
    + corner("NorthWest", -3141, -335, 400.031)
    + corner("NorthEast", -3055, -335, 400.031)
    + corner("SouthWest", -3141, -236, 400.031)
    + corner("SouthEast", -3055, -236, 400.031)
    + '\t\t"South"\n\t\t{\n\t\t\t"0"\t\t"3086"\n\t\t}\n'
    + '\t\t"Attributes"\t\t"0"\n\t\t"SpawnAttributes"\t\t"0"\n\t}\n}\n'
)
DST.write_text(text, encoding="utf-8")
print("BYTES", DST.stat().st_size, "PATH", DST)
